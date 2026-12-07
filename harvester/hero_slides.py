"""Homepage hero slides: one licensed cathedral photo per diocese.

Kept apart from ``site_builder`` so light tools (the Pages deploy step
``scripts/inject_page_heroes.py``) can read it without the harvester's
browser dependencies.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HeroSlide:
    """One slide of the homepage hero slider.

    Set ``image`` to a photo URL (a full ``https://`` URL, e.g. a Wikimedia
    Commons hotlink, or a path relative to ``docs/`` such as
    ``"assets/hero/slide-1.jpg"`` for a locally-hosted file) to use a real
    photo instead of the CSS gradient placeholder — see
    ``docs/assets/hero/README.md`` for details. Frank can swap these in
    without touching any generated HTML.

    ``credit`` is the small on-image attribution line legally required by
    CC-licensed photos (e.g. ``"Photo: Jane Doe / Wikimedia Commons / CC
    BY-SA 4.0"``) — leave as ``None`` for public-domain images or your own
    photos that need no credit.

    ``position`` is a CSS ``background-position`` value (default
    ``"center"``) — useful for tall/portrait source photos where the
    interesting part (e.g. cathedral spires) isn't in the vertical middle.
    """

    gradient: str
    eyebrow: str
    title: str
    subtitle: str
    diocese_key: str = ""
    image: str | None = None
    credit: str | None = None
    position: str = "center"


# Cathedral photos for the live dioceses, sourced from Wikimedia Commons.
# On-image credits stay off the hero (they clutter the photo). Attribution
# is kept on each slide record and shown once in a tiny homepage footer.
HERO_SLIDES: list[HeroSlide] = [
    HeroSlide(
        diocese_key="raphoe",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e8/"
            "Letterkenny_-_Cathedral_of_St._Eunan_and_St._Columba_-_20190421142600.jpg/"
            "1280px-Letterkenny_-_Cathedral_of_St._Eunan_and_St._Columba_-_20190421142600.jpg"
        ),
        credit="Photo: Dieglop / Wikimedia Commons / CC BY-SA 4.0",
        gradient="linear-gradient(135deg, #0f3d3d 0%, #1a6b6b 55%, #3fae9a 100%)",
        eyebrow="Raphoe Diocese",
        title="Cathedral of St. Eunan and St. Columba, Letterkenny",
        subtitle="This week's parish bulletins, in one place.",
    ),
    HeroSlide(
        diocese_key="derry",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/e1/"
            "Derry_St._Eugene%27s_Cathedral_2019_09_29.jpg/"
            "1280px-Derry_St._Eugene%27s_Cathedral_2019_09_29.jpg"
        ),
        credit="Photo: Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0",
        gradient="linear-gradient(135deg, #1f2f52 0%, #35508f 55%, #6f8fd4 100%)",
        eyebrow="Derry Diocese",
        title="St Eugene's Cathedral, Derry",
        subtitle="Read the PDF or the searchable text.",
    ),
    HeroSlide(
        diocese_key="down-and-connor",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c0/"
            "BELFAST%2C_St_Peter%27s_Cathedral_Ext_%2851103078079%29.jpg/"
            "1280px-BELFAST%2C_St_Peter%27s_Cathedral_Ext_%2851103078079%29.jpg"
        ),
        credit="Photo: The National Churches Trust / Wikimedia Commons / CC BY 2.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #4a2545 0%, #7a3b66 55%, #c47a9a 100%)",
        eyebrow="Down & Connor Diocese",
        title="St Peter's Cathedral, Belfast",
        subtitle="Works on any phone, tablet or computer.",
    ),
    HeroSlide(
        diocese_key="clogher",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2b/"
            "St_Macartans_Cathedral_Monaghan_Ireland.jpg/"
            "1280px-St_Macartans_Cathedral_Monaghan_Ireland.jpg"
        ),
        credit="Photo: Whoisjohngalt / Wikimedia Commons / CC BY-SA 4.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #2c2416 0%, #6b5428 55%, #c4a15a 100%)",
        eyebrow="Clogher Diocese",
        title="St Macartan's Cathedral, Monaghan",
        subtitle="The mother church of Clogher.",
    ),
    HeroSlide(
        diocese_key="cork-and-ross",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/e/ea/"
            "Cathedral_of_St._Mary_and_St._Anne%2C_Cork.jpg/"
            "1280px-Cathedral_of_St._Mary_and_St._Anne%2C_Cork.jpg"
        ),
        credit="Photo: William Murphy / Wikimedia Commons / CC BY-SA 2.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #1a2a4a 0%, #2f5f8f 55%, #7aa8d4 100%)",
        eyebrow="Cork and Ross Diocese",
        title="Cathedral of St Mary and St Anne, Cork",
        subtitle="This week's Cork and Ross parish bulletins.",
    ),
    HeroSlide(
        diocese_key="achonry",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/"
            "BallaghaderreenCathedral.jpg/1280px-BallaghaderreenCathedral.jpg"
        ),
        credit="Photo: JohnArmagh / Wikimedia Commons / CC BY-SA 3.0",
        position="center 40%",
        gradient="linear-gradient(135deg, #2a1f2e 0%, #5a4a6b 55%, #b39bc8 100%)",
        eyebrow="Achonry Diocese",
        title="Cathedral of the Annunciation and St Nathy, Ballaghaderreen",
        subtitle="This week's Achonry parish bulletins.",
    ),
    HeroSlide(
        diocese_key="ardagh-and-clonmacnoise",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c7/"
            "St_Mel%27s_Cathedral%2C_Longford_%2816168208807%29.jpg/"
            "1280px-St_Mel%27s_Cathedral%2C_Longford_%2816168208807%29.jpg"
        ),
        credit="Photo: J.W Photographic Collection / Wikimedia Commons / CC BY 2.0",
        position="center 45%",
        gradient="linear-gradient(135deg, #1f2a1f 0%, #3f6b4a 55%, #9ccf9f 100%)",
        eyebrow="Ardagh and Clonmacnoise Diocese",
        title="St Mel's Cathedral, Longford",
        subtitle="This week's Ardagh and Clonmacnoise parish bulletins.",
    ),
    HeroSlide(
        diocese_key="armagh",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d3/"
            "Armagh_Roman_Catholic_Cathedral_of_St._Patrick_2013_09_24.jpg/"
            "1280px-Armagh_Roman_Catholic_Cathedral_of_St._Patrick_2013_09_24.jpg"
        ),
        credit="Photo: Andreas F. Borchert / Wikimedia Commons / CC BY-SA 3.0",
        position="center 25%",
        gradient="linear-gradient(135deg, #1a2030 0%, #3a4a6b 55%, #8aa0c8 100%)",
        eyebrow="Armagh Diocese",
        title="St Patrick's Cathedral, Armagh",
        subtitle="This week's Armagh parish bulletins.",
    ),
    HeroSlide(
        diocese_key="cashel-and-emly",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a9/"
            "Thurles_-_Cathedral_of_the_Assumption%2C_Thurles_-_20200803112839.jpg/"
            "1280px-Thurles_-_Cathedral_of_the_Assumption%2C_Thurles_-_20200803112839.jpg"
        ),
        credit="Photo: Dieglop / Wikimedia Commons / CC BY-SA 4.0",
        position="center 40%",
        gradient="linear-gradient(135deg, #2a2218 0%, #6b5430 55%, #d4b56a 100%)",
        eyebrow="Cashel and Emly Diocese",
        title="Cathedral of the Assumption, Thurles",
        subtitle="This week's Cashel and Emly parish bulletins.",
    ),
    HeroSlide(
        diocese_key="cloyne",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/d/d4/"
            "St_Colman%27s_Cathedral%2C_Cobh.jpg/"
            "1280px-St_Colman%27s_Cathedral%2C_Cobh.jpg"
        ),
        credit="Photo: DeFacto / Wikimedia Commons / CC BY-SA 4.0",
        position="center 20%",
        gradient="linear-gradient(135deg, #1a2430 0%, #3a5a78 55%, #9ec0d8 100%)",
        eyebrow="Cloyne Diocese",
        title="St Colman's Cathedral, Cobh",
        subtitle="This week's Cloyne parish bulletins.",
    ),
    HeroSlide(
        diocese_key="dromore",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/e/e0/"
            "Newry_Cathedral_-_geograph.org.uk_-_1497510.jpg"
        ),
        credit="Photo: Henry Clark / Wikimedia Commons / CC BY-SA 2.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #241818 0%, #6b3030 55%, #d48a7a 100%)",
        eyebrow="Dromore Diocese",
        title="Cathedral of St Patrick and St Colman, Newry",
        subtitle="This week's Dromore parish bulletins.",
    ),
    HeroSlide(
        diocese_key="elphin",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/2/2c/"
            "County_Sligo_-_Cathedral_of_the_Immaculate_Conception%2C_Sligo_-_20240616012546.jpg/"
            "1280px-County_Sligo_-_Cathedral_of_the_Immaculate_Conception%2C_Sligo_-_20240616012546.jpg"
        ),
        credit="Photo: Olliebailie / Wikimedia Commons / CC BY-SA 4.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #1a2420 0%, #3a5a48 55%, #9ec8b0 100%)",
        eyebrow="Elphin Diocese",
        title="Cathedral of the Immaculate Conception, Sligo",
        subtitle="This week's Elphin parish bulletins.",
    ),
    HeroSlide(
        diocese_key="ferns",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/4/47/"
            "St_Aidan%27s_Cathedral%2C_Enniscorthy_-_geograph.org.uk_-_1543592.jpg"
        ),
        credit="Photo: Eirian Evans / Wikimedia Commons / CC BY-SA 2.0",
        position="center 25%",
        gradient="linear-gradient(135deg, #241c14 0%, #6b4a28 55%, #d4b080 100%)",
        eyebrow="Ferns Diocese",
        title="St Aidan's Cathedral, Enniscorthy",
        subtitle="This week's Ferns parish bulletins.",
    ),
    HeroSlide(
        diocese_key="killala",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1a/"
            "Ballina_St._Muredach%27s_Cathedral_2013_09_14.jpg/"
            "1280px-Ballina_St._Muredach%27s_Cathedral_2013_09_14.jpg"
        ),
        credit="Photo: Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #1a2430 0%, #3a5878 55%, #9eb8d4 100%)",
        eyebrow="Killala Diocese",
        title="St Muredach's Cathedral, Ballina",
        subtitle="This week's Killala parish bulletins.",
    ),
    HeroSlide(
        diocese_key="killaloe",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/"
            "Ennis_-_Ennis_Cathedral_-_20180705195117.jpg/"
            "1280px-Ennis_-_Ennis_Cathedral_-_20180705195117.jpg"
        ),
        credit="Photo: Ruhrfisch / Wikimedia Commons / CC BY-SA 4.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #241c18 0%, #6b4030 55%, #d4a080 100%)",
        eyebrow="Killaloe Diocese",
        title="Cathedral of Saints Peter and Paul, Ennis",
        subtitle="This week's Killaloe parish bulletins.",
    ),
    HeroSlide(
        diocese_key="kilmore",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/ae/"
            "Cavan_-_Cathedral_of_Saint_Patrick_and_Saint_Felim_-_20231116102819.jpg/"
            "1280px-Cavan_-_Cathedral_of_Saint_Patrick_and_Saint_Felim_-_20231116102819.jpg"
        ),
        credit="Photo: Olliebailie / Wikimedia Commons / CC BY-SA 4.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #1a2218 0%, #3a5830 55%, #a8c890 100%)",
        eyebrow="Kilmore Diocese",
        title="Cathedral of St Patrick and St Felim, Cavan",
        subtitle="This week's Kilmore parish bulletins.",
    ),
    HeroSlide(
        diocese_key="meath",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/3/34/"
            "Cathedral_of_Christ_the_King%2C_Mullingar%2C_2019.jpg/"
            "1280px-Cathedral_of_Christ_the_King%2C_Mullingar%2C_2019.jpg"
        ),
        credit="Photo: Scaramanga731 / Wikimedia Commons / CC BY-SA 4.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #1c1824 0%, #4a3860 55%, #c4b0d8 100%)",
        eyebrow="Meath Diocese",
        title="Cathedral of Christ the King, Mullingar",
        subtitle="This week's Meath parish bulletins.",
    ),
    HeroSlide(
        diocese_key="dublin",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/9/9e/"
            "St_Mary%27s_Pro-Cathedral_Interior%2C_Dublin%2C_Ireland_-_Diliff.jpg/"
            "1280px-St_Mary%27s_Pro-Cathedral_Interior%2C_Dublin%2C_Ireland_-_Diliff.jpg"
        ),
        credit="Photo: Diliff / Wikimedia Commons / CC BY-SA 3.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #1c1824 0%, #3a3860 55%, #b0b0d8 100%)",
        eyebrow="Dublin Diocese",
        title="St Mary's Pro-Cathedral, Dublin",
        subtitle="This week's Dublin parish bulletins.",
    ),
    HeroSlide(
        diocese_key="ossory",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/5/54/"
            "St_Mary%27s_Cathedral%2C_Kilkenny_-_geograph.org.uk_-_1537876.jpg/"
            "1280px-St_Mary%27s_Cathedral%2C_Kilkenny_-_geograph.org.uk_-_1537876.jpg"
        ),
        credit="Photo: Eirian Evans / Wikimedia Commons / CC BY-SA 2.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #241c14 0%, #584028 55%, #d4b080 100%)",
        eyebrow="Ossory Diocese",
        title="St Mary's Cathedral, Kilkenny",
        subtitle="This week's Ossory parish bulletins.",
    ),
    HeroSlide(
        diocese_key="tuam",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/a3/"
            "Tuam_Cathedral_of_the_Assumption_2009_09_14.jpg/"
            "1280px-Tuam_Cathedral_of_the_Assumption_2009_09_14.jpg"
        ),
        credit="Photo: Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #18241c 0%, #386048 55%, #b0d8c0 100%)",
        eyebrow="Tuam Diocese",
        title="Cathedral of the Assumption, Tuam",
        subtitle="This week's Tuam parish bulletins.",
    ),
    HeroSlide(
        diocese_key="waterford-and-lismore",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/0/02/"
            "Waterford_Holy_Trinity_Cathedral_2014_09_22.jpg/"
            "1280px-Waterford_Holy_Trinity_Cathedral_2014_09_22.jpg"
        ),
        credit="Photo: Andreas F. Borchert / Wikimedia Commons / CC BY-SA 4.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #241818 0%, #603838 55%, #d8b0b0 100%)",
        eyebrow="Waterford and Lismore Diocese",
        title="Holy Trinity Cathedral, Waterford",
        subtitle="This week's Waterford and Lismore parish bulletins.",
    ),
    HeroSlide(
        diocese_key="galway-kilmacduagh-and-kilfenora",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fa/"
            "Galway_Cathedral_(6915116802).jpg/"
            "1280px-Galway_Cathedral_(6915116802).jpg"
        ),
        credit="Photo: Miguel Mendez / Wikimedia Commons / CC BY 2.0",
        position="center 35%",
        gradient="linear-gradient(135deg, #182028 0%, #385060 55%, #b0c8d8 100%)",
        eyebrow="Galway Kilmacduagh and Kilfenora Diocese",
        title="Cathedral of Our Lady Assumed into Heaven and St Nicholas, Galway",
        subtitle="This week's Galway parish bulletins.",
    ),
    HeroSlide(
        diocese_key="kerry",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/f/fc/"
            "Killarney_-_St._Mary%27s_Cathedral_-_20170430213818.jpg/"
            "1280px-Killarney_-_St._Mary%27s_Cathedral_-_20170430213818.jpg"
        ),
        credit="Photo: Dieglop / Wikimedia Commons / CC BY-SA 4.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #1c2418 0%, #486038 55%, #b0d8a0 100%)",
        eyebrow="Kerry Diocese",
        title="St Mary's Cathedral, Killarney",
        subtitle="This week's Kerry parish bulletins.",
    ),
    HeroSlide(
        diocese_key="kildare-and-leighlin",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/4/4b/"
            "Carlow_Cathedral_-_geograph.org.uk_-_4195280.jpg/"
            "1280px-Carlow_Cathedral_-_geograph.org.uk_-_4195280.jpg"
        ),
        credit="Photo: Humphrey Bolton / Wikimedia Commons / CC BY-SA 2.0",
        position="center 25%",
        gradient="linear-gradient(135deg, #241c18 0%, #604838 55%, #d8c0a0 100%)",
        eyebrow="Kildare and Leighlin Diocese",
        title="Cathedral of the Assumption, Carlow",
        subtitle="This week's Kildare and Leighlin parish bulletins.",
    ),
    HeroSlide(
        diocese_key="limerick",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/5/59/"
            "Limerick_-_St_Johns_Cathedral_-_20240120031001.jpg/"
            "1280px-Limerick_-_St_Johns_Cathedral_-_20240120031001.jpg"
        ),
        credit="Photo: Dieglop / Wikimedia Commons / CC BY-SA 4.0",
        position="center 30%",
        gradient="linear-gradient(135deg, #1a2430 0%, #3a5068 55%, #a8c0d8 100%)",
        eyebrow="Limerick Diocese",
        title="St John's Cathedral, Limerick",
        subtitle="This week's Limerick parish bulletins.",
    ),
    HeroSlide(
        diocese_key="clonfert",
        image=(
            "https://upload.wikimedia.org/wikipedia/commons/thumb/a/af/"
            "Loughrea_Cathedral.jpg/1280px-Loughrea_Cathedral.jpg"
        ),
        credit="Photo: Vanessa Kennedy / Wikimedia Commons / CC BY 2.0",
        gradient="linear-gradient(135deg, #23331f 0%, #46663d 55%, #a9c79a 100%)",
        eyebrow="Clonfert Diocese",
        title="St Brendan's Cathedral, Loughrea",
        subtitle="This week's Clonfert parish bulletins.",
    ),
]
