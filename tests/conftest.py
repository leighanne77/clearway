import os
import sys

import pytest
import yaml

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)

from pipeline.pack import load_pack          # noqa: E402
from pipeline.run import run                 # noqa: E402

BATCH_FEED = os.path.join(ROOT, "data", "Jackets_Product_Data_Sample.xlsx")
WORKED_FEED = os.path.join(ROOT, "data", "Worked_Example_Input_and_Output.xlsx")
PACK_PATH = os.path.join(ROOT, "data", "Macys_Template_Jackets.xlsx")


@pytest.fixture(scope="session")
def pack():
    return load_pack(PACK_PATH)


@pytest.fixture(scope="session")
def cfg():
    with open(os.path.join(ROOT, "config", "macys_jackets.yaml")) as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def size_canon():
    with open(os.path.join(ROOT, "config", "size_canon.yaml")) as fh:
        return yaml.safe_load(fh)


@pytest.fixture(scope="session")
def clean_memory(tmp_path_factory):
    """Hermetic empty memory — tests must NOT depend on the mutable repo memory/ that the
    live app writes into."""
    d = tmp_path_factory.mktemp("mem")
    (d / "mappings.csv").write_text("scope,key,field,value,operator,ts\n")
    (d / "overrides.csv").write_text("sku,field,value,operator,ts\n")
    return str(d)


@pytest.fixture(scope="session")
def batch_result(clean_memory):
    return run(feed_path=BATCH_FEED, pack_path=PACK_PATH, memory_dir=clean_memory, log_path=None)


@pytest.fixture(scope="session")
def worked_result(clean_memory):
    return run(feed_path=WORKED_FEED, pack_path=PACK_PATH, memory_dir=clean_memory, log_path=None)
