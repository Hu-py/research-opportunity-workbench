import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from pathlib import Path
from fastapi.testclient import TestClient
import app

class Tests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(app, "DB", Path(tmp.name)/"test.db"))
        self.client = TestClient(app.app, base_url="http://localhost", headers={"X-Atlas":"local"})

    def test_local(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        data = self.client.post("/run",json={"query":"urban","weekly":True}).json()
        self.assertTrue(data["papers"])
        self.assertTrue(all("2026-12-15" <= x["date"] <= "2026-12-21" for x in data["papers"]))
        self.assertEqual(self.client.get("/history").json()["runs"], [data])

    def test_untrusted(self):
        self.assertEqual(self.client.post("/run",json={"query":"x"},headers={"origin":"https://x.org"}).status_code,403)

    def test_no_results(self):
        with patch.object(app,"generate") as model:
            self.assertFalse(self.client.post("/run",json={"query":"xyzxyznomatch","analyze":True}).json()["papers"])
            model.assert_not_called()

    def test_review(self):
        task = app.Task(query="urban", fields="income,age")
        papers,_ = app.retrieve(task)
        plan = dict(study_type="empirical", unit_of_analysis="person", outcome_field="income",
            baseline_method="mean", evaluation_metric="MAE", split_strategy="random",
            steps=["prepare rows","test predictions"], dataset_field_map=[dict(dataset_id="D1",fields=["income"])])
        good = dict(summary="draft",paper_ids=[papers[0]["id"]],dataset_ids=["D1"],execution_plan=plan)
        bad = dict(good,paper_ids=["invented"])
        with patch.object(app,"generate",side_effect=[bad,good]):
            result = app.review(task,papers)
            self.assertEqual(result["trace"],[["DATASET_ACCESS_NOT_VERIFIED","UNREGISTERED_PAPER"],["DATASET_ACCESS_NOT_VERIFIED"]])
        with patch.object(app,"generate",return_value=bad) as model:
            self.assertNotIn("summary",app.review(task,papers))
            self.assertEqual(model.call_count,2)

if __name__ == "__main__":
    unittest.main()
