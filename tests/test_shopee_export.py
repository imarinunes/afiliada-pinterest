import pytest

from robo.shopee_export import guess_column_map, load_export, parse_percent, parse_sales

SAMPLE = "tests/fixtures/export_sample.csv"


def test_load_export_maps_columns():
    ps = load_export(SAMPLE)
    p = ps[0]
    assert (p.item_id, p.name, p.price, p.sales, p.rating) == ("111", "Kit Xícaras Porcelana", 38.39, 4000, 4.9)
    assert p.commission == 0.33
    assert p.affiliate_url == "https://s.shopee.com.br/AbC111"


def test_load_export_skips_rows_without_link():
    assert [p.item_id for p in load_export(SAMPLE)] == ["111"]


@pytest.mark.parametrize("raw,val", [("23%", 0.23), ("0.23", 0.23), ("23", 0.23), ("12,5%", 0.125)])
def test_commission_percent_string(raw, val):
    assert parse_percent(raw) == pytest.approx(val)


@pytest.mark.parametrize("raw,val", [("4000", 4000), ("9mil+", 9000), ("1,2mil", 1200), ("1mi+", 1000000)])
def test_parse_sales(raw, val):
    assert parse_sales(raw) == val


def test_guess_column_map_fails_clearly_without_link_column():
    with pytest.raises(ValueError, match="link"):
        guess_column_map(["Nome", "Preço"])
