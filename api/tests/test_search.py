from overlap_api.funds.search import PlanEntry, SearchIndex, make_entry, tokens


def entry(i: int, name: str, amc: str = "Sample Mutual Fund", asset_class: str = "equity", plans=None):  # type: ignore[no-untyped-def]
    return make_entry(
        id=i,
        slug=name.lower().replace(" ", "-"),
        name=name,
        amc=amc,
        category="Equity Scheme",
        sub_category="Flexi Cap Fund",
        asset_class=asset_class,
        is_equity_oriented=asset_class == "equity",
        plans=tuple(plans or [PlanEntry(900000 + i, "direct", "growth", True)]),
    )


INDEX = SearchIndex(
    [
        entry(1, "Sample Flexi Cap Fund"),
        entry(2, "Sample Large & Mid Cap Fund"),
        entry(3, "Demo Flexi Cap Fund", amc="Demo Asset Mutual Fund"),
        entry(4, "Sample Liquid Fund", asset_class="debt"),
        entry(5, "Sample Flexicap Growth Opportunities Fund"),
    ]
)


def names(results) -> list[str]:  # type: ignore[no-untyped-def]
    return [e.name for e in results]


def test_tokens() -> None:
    assert tokens("Large & Mid-Cap") == ["large", "and", "mid", "cap"]


def test_prefix_match_and_ranking() -> None:
    r = names(INDEX.search("flexi"))
    assert r[0] == "Sample Flexi Cap Fund" or r[0] == "Demo Flexi Cap Fund"
    assert "Sample Liquid Fund" not in r


def test_every_word_must_match() -> None:
    assert names(INDEX.search("sample flexi")) == [
        "Sample Flexi Cap Fund",
        "Sample Flexicap Growth Opportunities Fund",
    ]
    assert INDEX.search("flexi zzz") == []


def test_amc_words_match() -> None:
    assert names(INDEX.search("demo asset")) == ["Demo Flexi Cap Fund"]


def test_filler_words_ignored() -> None:
    assert names(INDEX.search("the large and mid cap fund")) == ["Sample Large & Mid Cap Fund"]


def test_asset_class_filter() -> None:
    assert INDEX.search("liquid", asset_classes=frozenset({"equity"})) == []
    assert names(INDEX.search("liquid")) == ["Sample Liquid Fund"]


def test_search_by_amfi_code() -> None:
    assert names(INDEX.search("900003")) == ["Demo Flexi Cap Fund"]


def test_empty_query() -> None:
    assert INDEX.search("  ") == []
    assert INDEX.search("&&") == []


def test_default_plan_prefers_direct_growth() -> None:
    e = entry(
        9,
        "Sample Value Fund",
        plans=[
            PlanEntry(1, "regular", "growth", True),
            PlanEntry(2, "direct", "idcw", True),
            PlanEntry(3, "direct", "growth", False),
            PlanEntry(4, "direct", "growth", True),
        ],
    )
    assert e.default_plan is not None and e.default_plan.code == 4
