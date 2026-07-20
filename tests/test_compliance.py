"""Compliance suite — 7 assertions on R11 (streams, severities, workbook contract),
R20 (reference-price gate), and the untagged-IP recall net.
"""
import os
import tempfile

import openpyxl

from pipeline.compliance import SEVERITY, ip_recall_net
from pipeline.output import write_workbook
from pipeline.pack import load_pack
from tests.conftest import PACK_PATH

EXPECTED_COMPLIANCE = {"WARN_CARE_UNVERIFIED", "WARN_LEGAL_WARNING_UNVERIFIED", "WARN_REFERENCE_PRICE"}


def test_three_compliance_items_by_stream(batch_result):
    assert {d.reason for d in batch_result.compliance} == EXPECTED_COMPLIANCE
    assert len(batch_result.compliance) == 3
    assert all(d.stream == "compliance" for d in batch_result.compliance)
    assert all(d.stream == "operator" for d in batch_result.decisions)


def test_zero_p0(batch_result):
    assert batch_result.p0_count == 0


def test_severity_single_source(batch_result):
    for d in batch_result.decisions + batch_result.compliance:
        assert d.reason in SEVERITY, f"{d.reason} missing from SEVERITY"
        assert d.severity == SEVERITY[d.reason]
    assert set(SEVERITY.values()) <= {"P0", "P1", "P2"}
    assert {k for k, v in SEVERITY.items() if v == "P0"} == {"ERR_INVENTED_VALUE", "ERR_VALIDATION_FAIL"}


def test_reference_price_gate(batch_result):
    price = [d for d in batch_result.compliance if d.reason == "WARN_REFERENCE_PRICE"][0]
    assert price.severity == "P1"
    assert "bona fide" in price.question
    assert len(price.cells) == 45                       # every variant priced by the msrp policy


def test_care_and_legal_surface_for_signoff(batch_result):
    care = [d for d in batch_result.compliance if d.reason == "WARN_CARE_UNVERIFIED"][0]
    legal = [d for d in batch_result.compliance if d.reason == "WARN_LEGAL_WARNING_UNVERIFIED"][0]
    assert len(care.cells) == 51                        # defaults fill parents too — never silently
    assert len(legal.cells) == 45                       # legal is parent-exempt
    assert care.severity == "P1" and legal.severity == "P1"   # labeling-law fields are P1, never P2
    assert "FTC" in care.question and "Prop 65" in legal.question


def test_untagged_ip_recall_net():
    rows = [{"Style #": "T0002", "licensor": "",
             "productName": "Team NBA Warmup Jacket",
             "Product.Product Long Description": "official team graphics"}]
    hits = ip_recall_net(rows, ["NBA", "Disney"])
    assert len(hits) == 1
    assert hits[0].reason == "WARN_UNTAGGED_IP" and hits[0].stream == "compliance"
    assert ip_recall_net(rows, ["Disney"]) == []


def test_workbook_ledger_contract(batch_result):
    tmp = os.path.join(tempfile.mkdtemp(), "out.xlsx")
    write_workbook(batch_result, load_pack(PACK_PATH), tmp)
    wb = openpyxl.load_workbook(tmp)
    assert wb.sheetnames == ["Template", "Exceptions Ledger", "Validation Report"]  # 3 tabs, never a 4th
    led = wb["Exceptions Ledger"]
    streams = [row[0].value for row in led.iter_rows(min_row=2)]
    assert streams.count("operator") == 14 and streams.count("compliance") == 3
    template = wb["Template"]
    assert template.max_row == 52                       # header + 51 output rows
