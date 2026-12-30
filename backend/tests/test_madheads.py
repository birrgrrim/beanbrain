"""Reading MadHeads pages. The page here is made up, in the format of the site."""

import pytest

from app.scrapers.madheads import page_data, read_catalogue, read_product


def option(property_id, en, uk=None):
    return (
        f'{{option:{{property_id:{property_id},label:"{uk or en}",'
        f'i18n:[{{lang:"en",label:"{en}"}},{{lang:"uk",label:"{uk or en}"}}]}}}}'
    )


def variant(slug, roast, grind, weight, price):
    options = ",".join([option(27, roast), option(31, grind)])
    return (
        f'{{slug:"{slug}",price_retail:{price},price_wholesale:{price - 50},availability:"InStock",'
        f'weight:{weight},is_visible:true,rate:.5,options:[{options}]}}'
    )


CHARACTERISTICS = ",".join(
    [
        option(16, "ETHIOPIA", "Ефіопія"),
        option(39, "Washed"),
        option(27, "Espresso", "Еспресо"),
        option(27, "Filter", "Фільтр"),
        option(32, "Black tea", "Чорний чай"),
        option(32, "", "Персик"),
        option(35, "8/10"),
        option(29, "87,5"),
        option(14, "", "Коментар \\u003Cb\\u003E"),
    ]
)
BAGS = ",".join(
    [
        variant("abc-1", "Фільтр", "V-60", 250, 500),
        variant("abc-2", "Фільтр", "У зерні", 1000, 1800),
        variant("abc-3", "Фільтр", "У зерні", 250, 500),
        variant("abc-4", "Еспресо", "У зерні", 250, 450),
    ]
)


def product(label='The \\"Test\\"; bean', characteristics=CHARACTERISTICS, visible="true"):
    return (
        f'{{label:"{label}",is_visible:{visible},i18n:[{{lang:"en",label:"{label}"}}],'
        f'photos:[{{ext:"png",path:"\\u002Fp\\u002F1\\u002F"}}],'
        f"characteristics:[{characteristics}],variants:[{BAGS}]}}"
    )


def page(data):
    return (
        '<script>const data = [{"type":"data","data":{settings:new Map([["a",void 0]]),at:new Date(5),'
        f'none:new Set()}}}},null,{{"type":"data","data":{{{data}}}}}];\n</script>'
    )


def bag(slug):
    return read_product(page_data(page(f"product:{product()}"))["product"], slug)


def test_product():
    found = bag("abc-3")
    assert found.name == 'The "Test"; bean'
    assert (found.origin, found.process, found.sweetness, found.score) == ("ETHIOPIA", "Washed", 8, 87.5)
    assert found.flavor_descriptors == {"en": ["Black tea", "Персик"], "uk": ["Чорний чай", "Персик"]}
    assert found.roaster_comment == {"uk": "Коментар <b>"}
    assert found.image_url == "https://api.madheadscoffee.com/cdn/p/1/large.png"


@pytest.mark.parametrize(
    ("slug", "roast", "price", "weight"),
    [("abc-2", "Filter", 1800, 1000), ("abc-4", "Espresso", 450, 250), ("other", "Filter", 500, 250)],
)
def test_link_decides_the_roast_and_price(slug, roast, price, weight):
    found = bag(slug)
    assert (found.roast_level, found.price, found.weight) == (roast, price, weight)


def test_other_products_are_refused():
    hoodie = page_data(page(f"product:{product(characteristics=option(12, 'Black'))}"))["product"]
    with pytest.raises(ValueError, match="not coffee"):
        read_product(hoodie)


def test_catalogue_has_each_roast_once():
    products = ",".join([product(), product(visible="false"), product(characteristics=option(12, "Black"))])
    data = page(f"welcome:{{categories:[{{id:3,products:[{products}]}},{{id:6,products:[{product()}]}}]}}")
    assert {(c.roast_level, c.roastery_url.split("/")[-1]) for c in read_catalogue(data)} == {
        ("Filter", "abc-3"),
        ("Espresso", "abc-4"),
    }


@pytest.mark.parametrize("html", ["<html></html>", "const data = [{a:function(){}}];\n"])
def test_unexpected_page(html):
    with pytest.raises(ValueError, match="SvelteKit data"):
        page_data(html)
