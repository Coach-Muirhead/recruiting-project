"""Parser checks against small pages shaped like real Sidearm roster/coaches/RSS markup.
Run: python -m pytest -q   (or python test_parse.py)"""
from scrape import clean_roster, camp_date, parse_sidearm_roster, parse_sidearm_coaches, parse_roster_staff, parse_rss_camps, norm_year, split_hometown

ROSTER_TABLE = """
<h2>2026 Baseball Roster</h2>
<table><thead><tr><th>#</th><th>Full Name</th><th>Pos.</th><th>Yr.</th><th>Ht.</th><th>Hometown / High School</th></tr></thead>
<tbody>
<tr><td>14</td><td>Chris Salmon</td><td>C</td><td>So.</td><td>6-1</td><td>Ewing, N.J. / Ewing</td></tr>
<tr><td>20</td><td>Connor Lamanteer</td><td>P</td><td>R-Jr.</td><td>5-10</td><td>Vineland, N.J. / Holy Spirit</td></tr>
<tr><td>9</td><td>Scott Newman</td><td>OF</td><td>5th</td><td>6-0</td><td>Glenview, IL / Glenbrook South</td></tr>
</tbody></table>"""

ROSTER_CARDS = """
<span>2027 Baseball Roster</span>
<li class="sidearm-roster-player"><div class="sidearm-roster-player-name"><h3>Ryan Jaros</h3></div>
<span class="sidearm-roster-player-position">INF</span><span class="sidearm-roster-player-academic-year">Sr.</span>
<span class="sidearm-roster-player-hometown">Cranford, N.J.</span></li>"""

COACHES = """
<table><tr><th>Name</th><th>Title</th><th>Email Address</th></tr>
<tr><th scope="row">Mike Dickson</th><td>Head Coach</td><td><a href="mailto:dickson@rowan.edu">dickson@rowan.edu</a></td></tr>
<tr><td>Chris Rollins</td><td>Assistant Coach</td><td></td></tr>
<tr><td>Adam Pallone</td><td>Senior Athletic Trainer (Baseball)</td><td></td></tr></table>"""

RSS = """<rss><channel>
<item><title>Baseball to Host Prospect Camp</title><link>https://x.edu/news/1</link><pubDate>Tue, 17 Jun 2026</pubDate></item>
<item><title>Baseball wins opener</title><link>https://x.edu/news/2</link></item>
</channel></rss>"""


def test_table_roster():
    season, rows = parse_sidearm_roster(ROSTER_TABLE)
    assert season == "2026"
    assert rows == ["Chris Salmon|C|So|Ewing, NJ", "Connor Lamanteer|P|Jr|Vineland, NJ", "Scott Newman|OF|Gr|Glenview, IL"]


def test_card_roster():
    season, rows = parse_sidearm_roster(ROSTER_CARDS)
    assert season == "2027" and rows == ["Ryan Jaros|INF|Sr|Cranford, NJ"]


def test_coaches():
    assert parse_sidearm_coaches(COACHES) == [["Mike Dickson", "Head Coach", "dickson@rowan.edu"], ["Chris Rollins", "Assistant Coach", ""]]


def test_camps_only():
    camps = parse_rss_camps(RSS)
    assert len(camps) == 1 and camps[0]["u"] == "https://x.edu/news/1"
    assert camp_date("BASEBALL TO HOLD PROSPECT CLINIC ON AUG. 29TH", "Mon, 20 Jul 2026 09:42:00 EST") == ("2026-08-29", True)
    assert camp_date("Winter camp registration open", "Mon, 20 Jul 2026 09:42:00 EST") == ("2026-07-20", False)


def test_normalisers():
    assert [norm_year(x) for x in ["FR", "Fy.", "R-So.", "GRD", "Fifth Year"]] == ["Fr", "Fr", "So", "Gr", "Gr"]
    assert split_hometown("Lansdale, Pa. / La Salle") == "Lansdale, PA"
    assert split_hometown("Hometown Mission Viejo, Calif.") == "Mission Viejo, CA"
    assert split_hometown("Shawnee, OK /") == "Shawnee, OK"
    assert split_hometown("Charleston, W.Va.") == "Charleston, WV"
    assert split_hometown("Daegu, South Korea") == "Daegu, South Korea"


def test_person_cards_skip_staff():
    card = lambda name, stats, home: f'''<div class="s-person-card"><span class="s-person-details__personal-single-line">{name}</span>
      {"".join(f'<span class="s-person-details__bio-stats-item">{x}</span>' for x in stats)}
      <span class="s-person-card__content__person__location-item">{home}</span></div>'''
    html = card("Sam York", ["Position INF", "Academic Year Jr."], "Hometown El Dorado, Ark.") + \
           card("John Dunn Associate Director of Equipment Services /Baseball Phone 292-1679", [], "") + \
           card("Elizabeth Allred Sports Dietitian", [], "")
    _, rows = parse_sidearm_roster(html)
    assert rows == ["Sam York|INF|Jr|El Dorado, AR"], rows



def test_clean_roster():
    kept = "Sam York|INF|Jr|Hometown El Dorado, Ark.\nMark Wasikowski|||\nLindsey Bingham Academic Advisor /Baseball Phone 541|||\nJo Lee||So|Ada, OK"
    assert clean_roster(kept) == "Sam York|INF|Jr|El Dorado, AR\nJo Lee||So|Ada, OK"


def test_header_row_without_th():
    html = """<table><tr><td><strong>Jersey #</strong></td><td><strong>Name</strong></td><td><strong>Position</strong></td><td><strong>Class</strong></td></tr>
    <tr><td>1</td><td>Elijah Harrell</td><td>Infield</td><td>Freshman</td></tr></table>"""
    assert parse_sidearm_roster(html)[1] == ["Elijah Harrell|Infield|Fr|"]


def test_wmt_nuxt_roster():
    # flat Nuxt payload as WMT Digital sites embed it: objects point at their values by index
    import json
    d = [{"roster": 1}, ["ShallowReactive", 2], {"players": 3}, [4, 12],
         {"id": 5, "player": 6, "roster_id": 9, "roster": 10, "player_position": 16, "class_level": 17},
         1, {"full_name": 7, "hometown": 8, "class_level": 18, "player_position": 16}, "Roch Cholowsky", "Chandler, Ariz.", 1,
         {"name": 11}, "2026 Baseball Roster",
         {"id": 13, "player": 14, "roster_id": 9, "roster": 10, "player_position": 19, "class_level": 20},
         2, {"full_name": 15, "hometown": 21, "class_level": 20, "player_position": 19}, "Cal Randall",
         {"abbreviation": "INF", "name": "INF"}, {"name": "Jr.", "abbreviation": "Jr."}, {"name": "Fr.", "abbreviation": None},
         {"abbreviation": "RHP", "name": "RHP"}, {"name": "R-So.", "abbreviation": None}, "Discovery Bay, Calif."]
    html = f'<div class="roster-list-item"></div><script type="application/json" id="__NUXT_DATA__" data-ssr="true">{json.dumps(d)}</script>'
    season, rows = parse_sidearm_roster(html)
    assert season == "2026", season
    assert rows == ["Roch Cholowsky|INF|Jr|Chandler, AZ", "Cal Randall|RHP|So|Discovery Bay, CA"], rows


def test_staff_on_roster_page():
    """Newer Sidearm/WMT sites have no /coaches page (404); the staff is on the roster page in list or card form."""
    html = """
<div class="roster-staff-members"><div class="roster-staff-members__block"><h2>Baseball Coaching Staff</h2>
<ul><li class="roster-list-item"><h3><a href="/staff/a" class="roster-list-item__title">John Savage</a></h3>
<strong class="roster-list-item__profile-field roster-list-item__profile-field--position">Head Coach</strong></li></ul>
<div class="roster-card-item"><h3 class="roster-card-item__title"><a class="roster-card-item__title-link">Nate Yeskie</a></h3>
<div class="roster-card-item__position">Pitching Coach</div><a href="mailto:ny@x.edu">email</a></div>
<div class="roster-card"><h3 class="roster-card__title"><a class="roster-card__title-link">Erik Bakich</a></h3>
<span class="roster-card__position">Head Coach, Hitting Coach</span></div>
<div class="roster-card"><h3 class="roster-card__title"><a class="roster-card__title-link">Pat Lens</a></h3>
<span class="roster-card__position">Team Photographer</span></div>
<div class="roster-card"><h3 class="roster-card__title"><a class="roster-card__title-link">Sam Ice</a></h3>
<span class="roster-card__position">Sports Medicine</span></div>
</div></div>"""
    assert parse_roster_staff(html) == [["John Savage", "Head Coach", ""], ["Nate Yeskie", "Pitching Coach", "ny@x.edu"],
                                        ["Erik Bakich", "Head Coach, Hitting Coach", ""]], parse_roster_staff(html)
    assert parse_roster_staff(ROSTER_TABLE) == []



def test_embedded_players_roster():
    """Template-driven Sidearm pages (George Mason, Bradley) carry the roster as JSON in a script, not as markup."""
    import json
    ps = [{"first_name": "Jake", "last_name": "Alvarez", "hometown": "El Paso, Texas", "position_short": "RHP", "academic_year_short": "Jr.", "rp_hide": False},
          {"first_name": "Hidden", "last_name": "Player", "hometown": None, "position_short": "C", "academic_year_short": "Fr.", "rp_hide": True},
          {"first_name": "Will", "last_name": "Bologna", "hometown": None, "position_short": "INF", "academic_year_short": "Fr."}]
    html = f'<h1>2027 Baseball Roster</h1><script>var a = {{"players":[{{"id":1}}]}}; var obj = {{"data":{{"players":{json.dumps(ps)},"x":1}}}};</script>'
    season, rows = parse_sidearm_roster(html)
    assert season == "2027", season
    assert rows == ["Jake Alvarez|RHP|Jr|El Paso, TX", "Will Bologna|INF|Fr|"], rows
    assert parse_sidearm_roster('<h1>2027 Baseball Roster</h1><script>{"players":[]}</script>') == ("2027", [])


def test_school_ids_unique():
    """Two schools sharing an id overwrite each other on the site (ids are cut to 28 letters)."""
    import csv, collections, pathlib
    rows = list(csv.DictReader((pathlib.Path(__file__).parent / "schools.csv").open()))
    dup = [i for i, n in collections.Counter(r["id"] for r in rows).items() if n > 1]
    assert not dup, dup


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
