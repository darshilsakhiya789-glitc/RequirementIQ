"""Offline unit tests. The optional LangChain test also uses no API key."""
import copy
import importlib.util
import json
import unittest

from schemas import (
    Requirements, Gaps, UserStories, DatabaseDesign, APIDesign,
    TestCases, Milestones, Contradictions,
)
from report import sections, markdown_report, section_blocks, escape_text
from validation import check_plan

# Small artificial data used only by the tests; not loaded into the application.
PLAN = {
    "idea": "A student tracker that records grades.",
    "requirements": {
        "project_name": "Student Tracker",
        "actors": ["Teacher"],
        "functional": [
            {"id": "FR-01", "description": "Record grades", "status": "stated",
             "basis": "Records grades"}
        ],
        "non_functional": [
            {"id": "NFR-01", "description": "Restrict grade access",
             "status": "suggested", "basis": "Student privacy"}
        ],
    },
    "gaps": {"items": [{"category": "ambiguous", "question": "Who may view grades?",
                        "impact": "Access restrictions", "suggested_options": ["Teacher only"]}]},
    "stories": {"items": [{"id": "US-01", "actor": "Teacher", "goal": "record grades",
                           "benefit": "grades are saved", "acceptance_criteria": ["Grade is saved"],
                           "requirement_ids": ["FR-01"]}]},
    "database": {"tables": [{"name": "grades", "purpose": "Store grades",
                             "columns": [{"name": "grade_id", "data_type": "Integer",
                                          "constraint": "PK"}],
                             "requirement_ids": ["FR-01"]}],
                 "relationships": [], "assumptions": ["Persistent storage is suggested"]},
    "api": {"endpoints": [{"method": "POST", "path": "/grades", "purpose": "Record grade",
                           "access": "Teacher", "request_fields": ["grade"],
                           "response_fields": ["grade_id"], "requirement_ids": ["FR-01"]}],
            "assumptions": ["Web API is suggested"]},
    "tests": {"items": [{"id": "TC-01", "category": "positive", "scenario": "Save valid grade",
                         "expected_result": "Stored", "requirement_ids": ["FR-01"]}]},
    "milestones": {"items": [{"id": "M-01", "name": "Grade storage", "tasks": ["Create table"],
                              "depends_on": [], "requirement_ids": ["FR-01"]}]},
    "contradictions": {"issues": [], "limitations": ["Manual review is necessary"]},
    "validation_warnings": [],
}
SCHEMAS = {
    "requirements": Requirements, "gaps": Gaps, "stories": UserStories,
    "database": DatabaseDesign, "api": APIDesign, "tests": TestCases,
    "milestones": Milestones, "contradictions": Contradictions,
}


class ProjectTests(unittest.TestCase):
    def test_all_eight_schemas(self):
        for key, schema in SCHEMAS.items():
            with self.subTest(key=key):
                self.assertEqual(schema.model_validate(PLAN[key]).model_dump(), PLAN[key])

    def test_valid_references(self):
        self.assertEqual(check_plan(PLAN), [])

    def test_reference_and_dependency_errors(self):
        plan = copy.deepcopy(PLAN)
        plan["tests"]["items"][0]["requirement_ids"] = ["FR-99"]
        plan["milestones"]["items"][0]["depends_on"] = ["M-01"]
        warnings = check_plan(plan)
        self.assertTrue(any("unknown requirement FR-99" in w for w in warnings))
        self.assertTrue(any("No test case" in w for w in warnings))
        self.assertTrue(any("not an earlier milestone" in w for w in warnings))

    def test_duplicates(self):
        plan = copy.deepcopy(PLAN)
        plan["requirements"]["functional"].append(plan["requirements"]["functional"][0])
        plan["api"]["endpoints"].append(plan["api"]["endpoints"][0])
        warnings = check_plan(plan)
        self.assertTrue(any("Duplicate requirement ID" in w for w in warnings))
        self.assertTrue(any("Duplicate API endpoint" in w for w in warnings))

    def test_markdown_export(self):
        result = sections(PLAN)
        self.assertEqual(len(result), 8)
        report = markdown_report(PLAN)
        for name in result:
            self.assertIn("## " + name, report)
        self.assertIn("POST /grades", report)
        self.assertIn("not executed tests", report)
        self.assertIn("Student Tracker", report)

    def test_user_facing_report_labels(self):
        modules = section_blocks(PLAN)
        self.assertEqual(len(modules), 8)
        requirements = "\n".join(modules["Requirements"])
        self.assertIn("From your project description", requirements)
        self.assertIn("Suggested — needs your approval", requirements)
        self.assertIn("Expected result:","".join(modules["Test cases"]))
        self.assertIn("Phase 1", "".join(modules["Development milestones"]))
        self.assertNotIn("RunnableParallel", markdown_report(PLAN))
        self.assertNotIn("Automated reference checks", markdown_report(PLAN))

    def test_empty_sections_remain_readable(self):
        plan = copy.deepcopy(PLAN)
        for key in ["gaps", "stories", "tests", "milestones"]:
            plan[key]["items"] = []
        plan["database"]["tables"] = []
        plan["database"]["assumptions"] = []
        plan["api"]["endpoints"] = []
        plan["api"]["assumptions"] = []
        modules = section_blocks(plan)
        self.assertEqual(len(modules), 8)
        self.assertTrue(all(blocks for blocks in modules.values()))
        self.assertIn("No database tables", modules["Database design"][0])
        self.assertIn("No API endpoints", modules["API specifications"][0])

    def test_safe_output_text(self):
        text = escape_text("<script> **bold** | [link](https://example.com)")
        self.assertNotIn("<script>", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertIn(r"\|", text)
        self.assertIn(r"\*\*bold\*\*", text)

    @unittest.skipUnless(importlib.util.find_spec("streamlit"), "Streamlit not installed")
    def test_ui_with_fake_generation(self):
        # AppTest exercises the real Streamlit UI without a network or API key.
        import sys
        from pathlib import Path
        from types import ModuleType
        from unittest.mock import patch
        from streamlit.testing.v1 import AppTest

        fake_chains = ModuleType("chains")
        fake_config = ModuleType("config")

        def fake_generate(idea, model, fallback, max_concurrency, progress):
            progress("Backend chain stage: not for the user interface")
            plan = copy.deepcopy(PLAN)
            plan["idea"] = idea
            return plan

        fake_chains.generate_plan = fake_generate
        fake_config.get_models = lambda: (None, None)
        fake_config.concurrency_limit = lambda: 2

        with patch.dict(sys.modules, {"chains": fake_chains, "config": fake_config}):
            app = AppTest.from_file(str(Path(__file__).with_name("app.py")))
            app.run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.text_area), 1)
            app.text_area(key="project_idea").set_value(PLAN["idea"])
            app.button[0].click().run()
            self.assertFalse(app.exception)
            self.assertIn("Student Tracker", [header.value for header in app.header])
            self.assertIn("Requirements", [header.value for header in app.header])
            visible_text = " ".join(element.value for element in app.markdown)
            self.assertNotIn("Backend chain stage", visible_text)
            app.selectbox(key="report_section").select("API specifications").run()
            self.assertFalse(app.exception)
            self.assertIn("API specifications", [header.value for header in app.header])
            self.assertNotIn("Requirements", [header.value for header in app.header])

    @unittest.skipUnless(importlib.util.find_spec("langchain_core"), "LangChain not installed")
    def test_lcel_pipeline_without_api(self):
        from langchain_core.messages import AIMessage
        from langchain_core.runnables import RunnableLambda
        from chains import generate_plan

        class FakeModel(RunnableLambda):
            def __init__(self, fail_schema=None):
                super().__init__(lambda message: AIMessage(content=json.dumps(PLAN["milestones"])))
                self.fail_schema = fail_schema

            def with_structured_output(self, schema, **kwargs):
                def respond(message):
                    if schema is self.fail_schema:
                        raise RuntimeError("Simulated model failure")
                    for key, expected_schema in SCHEMAS.items():
                        if schema is expected_schema:
                            return schema.model_validate(PLAN[key])
                    raise ValueError("Unexpected schema")
                return RunnableLambda(respond)

        calls = []
        # Force the primary API design chain to fail and use the fallback.
        result = generate_plan(PLAN["idea"], FakeModel(APIDesign), FakeModel(), progress=calls.append)
        self.assertEqual(result, PLAN)
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
