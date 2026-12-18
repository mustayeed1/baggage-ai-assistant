import pytest

from bsm_parser import BsmParseError, parse_bsm

LOCAL_BSM = """
BSM
.V/1LDOH
.F/QR0001/18DEC/LHR/Y
.N/0157123456001
.P/1KHAN/AHMEDMR
.W/K/1/23
ENDBSM
"""

TRANSFER_BSM = """
BSM
CHG
.V/1TDOH
.I/QR0702/18DEC/JFK/J
.F/QR0001/18DEC/LHR/J
.O/BA0123/19DEC/EDI/J
.N/0157123456002
.P/2KHAN/AHMEDMR/SARAMRS
.W/K/2/41
.S/Y/03A
.L/ABC123
ENDBSM
"""


def test_local_bag():
    bsm = parse_bsm(LOCAL_BSM)
    assert bsm.status == "NEW"
    assert bsm.source == "local"
    assert bsm.station == "DOH"
    assert bsm.outbound.flight_number == "QR0001"
    assert bsm.outbound.destination == "LHR"
    assert bsm.bag_tags == ["0157123456"]
    assert bsm.passengers == ["KHAN/AHMEDMR"]
    assert bsm.weight.pieces == 1 and bsm.weight.total == 23


def test_transfer_bag_with_consecutive_tags():
    bsm = parse_bsm(TRANSFER_BSM)
    assert bsm.status == "CHG"
    assert bsm.source == "transfer"
    assert bsm.inbound.flight_number == "QR0702"
    assert bsm.onward[0].destination == "EDI"
    assert bsm.bag_tags == ["0157123456", "0157123457"]
    assert bsm.passengers == ["KHAN/AHMEDMR", "KHAN/SARAMRS"]
    assert bsm.authority_to_load == "Y" and bsm.seat == "03A"
    assert bsm.pnr == "ABC123"


def test_missing_weight_is_allowed():
    bsm = parse_bsm(LOCAL_BSM.replace(".W/K/1/23\n", ""))
    assert bsm.weight is None


def test_unknown_element_is_kept_not_lost():
    bsm = parse_bsm(LOCAL_BSM.replace("ENDBSM", ".Z/SOMETHING\nENDBSM"))
    assert bsm.unparsed == [".Z/SOMETHING"]


def test_rejects_bad_tag():
    with pytest.raises(BsmParseError):
        parse_bsm(LOCAL_BSM.replace("0157123456001", "01571234"))


def test_rejects_missing_end():
    with pytest.raises(BsmParseError):
        parse_bsm(LOCAL_BSM.replace("ENDBSM", ""))