"""RequirementIQ's eight chains and their execution order."""
import json

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableLambda, RunnableParallel, RunnablePassthrough

from schemas import (
    Requirements, Gaps, UserStories, DatabaseDesign, APIDesign,
    TestCases, Milestones, Contradictions,
)
from prompts import (
    requirements_prompt, gaps_prompt, stories_prompt, database_prompt, api_prompt,
    tests_prompt, milestones_prompt, contradictions_prompt,
)
from validation import check_plan


def structured_chain(prompt, model, schema, fallback=None):
    # LCEL: prompt -> structured LLM response -> validated Python dictionary.
    def to_dict(result):
        return schema.model_validate(result).model_dump()

    chain = prompt | model.with_structured_output(schema, method="json_schema")
    chain = chain | RunnableLambda(to_dict)

    if fallback is not None:
        second_chain = prompt | fallback.with_structured_output(schema, method="json_schema")
        second_chain = second_chain | RunnableLambda(to_dict)
        chain = chain.with_fallbacks([second_chain])

    return chain


def create_chains(model, fallback=None):
    requirements_chain = structured_chain(requirements_prompt, model, Requirements, fallback)
    gaps_chain = structured_chain(gaps_prompt, model, Gaps, fallback)
    stories_chain = structured_chain(stories_prompt, model, UserStories, fallback)
    database_chain = structured_chain(database_prompt, model, DatabaseDesign, fallback)
    api_chain = structured_chain(api_prompt, model, APIDesign, fallback)
    tests_chain = structured_chain(tests_prompt, model, TestCases, fallback)

    # Demonstrate an explicit output parser for one module.
    # The parser converts the model's JSON response into a Milestones object.
    parser = PydanticOutputParser(pydantic_object=Milestones)
    prompt = milestones_prompt.partial(format_instructions=parser.get_format_instructions())
    milestones_chain = prompt | model | parser
    # If ordinary JSON parsing fails, retry this module using native structured output.
    native_prompt = milestones_prompt.partial(
        format_instructions="Use the native response schema."
    )
    native_chain = structured_chain(native_prompt, model, Milestones, fallback)
    milestones_chain = milestones_chain | RunnableLambda(lambda result: result.model_dump())
    milestones_chain = milestones_chain.with_fallbacks([native_chain])

    contradictions_chain = structured_chain(
        contradictions_prompt, model, Contradictions, fallback
    )

    return {
        "requirements": requirements_chain,
        "gaps": gaps_chain,
        "stories": stories_chain,
        "database": database_chain,
        "api": api_chain,
        "tests": tests_chain,
        "milestones": milestones_chain,
        "contradictions": contradictions_chain,
    }


def design_input(data):
    # RunnableLambda prepares the input shared by the four design chains.
    return {
        "idea": data["idea"],
        "requirements": json.dumps(data["requirements"], ensure_ascii=False),
    }


def generate_plan(idea, model, fallback=None, max_concurrency=2, progress=print):
    if not idea.strip():
        raise ValueError("Provide a software project idea.")

    chains = create_chains(model, fallback)
    settings = {"max_concurrency": max_concurrency}

    # Stage 1: keep the idea AND add the extracted requirements.
    progress("1/4 · Extracting requirements")
    first_stage = RunnablePassthrough.assign(requirements=chains["requirements"])
    plan = first_stage.invoke({"idea": idea.strip()}, config=settings)

    # Stage 2: all four independent chains receive the same requirements.
    progress("2/4 · Analyzing gaps, stories, database and APIs")
    design_chain = RunnableLambda(design_input) | RunnableParallel(
        gaps=chains["gaps"],
        stories=chains["stories"],
        database=chains["database"],
        api=chains["api"],
    )
    plan.update(design_chain.invoke(plan, config=settings))

    # Stage 3: both chains need the design generated in Stage 2.
    progress("3/4 · Generating test cases and milestones")
    planning_chain = RunnableParallel(
        tests=chains["tests"],
        milestones=chains["milestones"],
    )
    context = {"context": json.dumps(plan, ensure_ascii=False)}
    plan.update(planning_chain.invoke(context, config=settings))

    # Stage 4: check the FULL specification, not just the original idea.
    progress("4/4 · Reviewing contradictions")
    plan["contradictions"] = chains["contradictions"].invoke(
        {"context": json.dumps(plan, ensure_ascii=False)}, config=settings
    )
    plan["validation_warnings"] = check_plan(plan)
    return plan
