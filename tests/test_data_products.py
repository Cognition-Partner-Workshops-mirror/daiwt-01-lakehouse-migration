import json
from pathlib import Path
import re

import yaml


PRODUCTS = Path(__file__).resolve().parents[1] / "src" / "data_products"


def test_dashboard_datasets_reference_metric_view_dimensions_and_measures():
    dashboard = json.loads((PRODUCTS / "nordvik_bank_performance.lvdash.json").read_text())
    metric_views = {
        file.stem: yaml.safe_load(file.read_text())
        for file in (PRODUCTS / "metric_views").glob("mv_*.yml")
    }
    assert set(metric_views) == {
        "mv_bank_kpis_monthly", "mv_customer_health", "mv_digital_engagement", "mv_branch_league",
    }
    assert [page["displayName"] for page in dashboard["pages"] if page["pageType"] == "PAGE_TYPE_CANVAS"] == [
        "Executive KPIs", "Customer Health", "Digital & Card Engagement", "Branch League",
    ]
    datasets = set()
    referenced_views = set()
    for dataset in dashboard["datasets"]:
        assert dataset["name"] not in datasets
        datasets.add(dataset["name"])
        sql = "".join(dataset["queryLines"])
        view_name, = re.findall(r"\bFROM (mv_\w+)\b", sql)
        referenced_views.add(view_name)
        metric_view = metric_views[view_name]
        measures = {measure["name"] for measure in metric_view["measures"]}
        queried_measures = set(re.findall(r"\bMEASURE\((\w+)\)", sql))
        assert queried_measures and queried_measures <= measures
        dimensions = {dimension["name"] for dimension in metric_view["dimensions"]}
        selected_dimensions = sql.removeprefix("SELECT ").split("MEASURE(", 1)[0].strip().rstrip(",").split(", ")
        assert set(selected_dimensions) <= dimensions
    assert referenced_views == set(metric_views)

    for page in dashboard["pages"]:
        for layout in page["layout"]:
            widget = layout["widget"]
            queries = {query["name"]: query["query"] for query in widget.get("queries", [])}
            assert all(query["datasetName"] in datasets for query in queries.values())
            if widget.get("spec", {}).get("widgetType", "").startswith("filter-"):
                for field in widget["spec"]["encodings"]["fields"]:
                    query = queries[field["queryName"]]
                    assert field["fieldName"] in {entry["name"] for entry in query["fields"]}
