from backend.audit import mask_client


def test_ipv4_keeps_first_two_octets():
    assert mask_client("203.0.113.7") == "203.0.x.x"


def test_ipv6_keeps_site_prefix():
    assert mask_client("2001:0db8:0001:0002::1") == "2001:db8:1:…"


def test_non_ip_is_hidden():
    assert mask_client("testclient") == "anonymous"
