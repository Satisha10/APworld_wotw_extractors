"""
Converts a paths.wotwl file into a set_rules function.

Run `parse_rules()` to extract the rules from the `paths.wotwl` file.
See https://github.com/ori-community/wotw-seedgen/tree/main/wotw_seedgen to get this file.
"""

import re
from typing import Any

# %% Data and global variables


# TODO See for TP names here and in the options
name_convert: dict[str, str] = {  # Translation of the item names
    "DoubleJump": "Double Jump",
    "WaterDash": "Water Dash",
    "WaterBreath": "Water Breath",
    "TripleJump": "Triple Jump",
    "Water": "Clean Water",
    "BurrowsTP": "Midnight Burrows TP",
    "DenTP": "Howl's Den TP",
    "EastPoolsTP": "Central Luma TP",
    "DepthsTP": "Mouldwood Depths TP",
    "WellspringTP": "Wellspring TP",
    "ReachTP": "Baur's Reach TP",
    "HollowTP": "Kwolok's Hollow TP",
    "WestWoodsTP": "Woods Entrance TP",
    "EastWoodsTP": "Woods Exit TP",
    "WestWastesTP": "Feeding Grounds TP",
    "EastWastesTP": "Central Wastes TP",
    "OuterRuinsTP": "Outer Ruins TP",
    "WillowTP": "Willow's End TP",
    "MarshTP": "Inkwater Marsh TP",
    "GladesTP": "Glades TP",
    "WestPoolsTP": "Luma Boss TP",
    "InnerRuinsTP": "Inner Ruins TP",
    "ShriekTP": "Shriek TP",
    "Ore": "Gorlek Ore",
}


## Regex patterns
### Setting up the data
r_comment = re.compile(r" *#")  # Detects comments
r_indent = re.compile(r"^ *")  # Used for indents
r_trailing = re.compile(r" *$")  # Trailing space

### First step of parsing
r_requirement = re.compile(r"requirement ([a-zA-Z.]*):")
# Match anchor data only with the coordiantes part
r_anchor_coord = re.compile(r"anchor ([a-zA-Z.]*) at ([-\d]*),([-\d]*):")
# Match anchor data with or without the coordiantes part
r_anchor = re.compile(r"anchor ([a-zA-Z.]*).*?:")
r_region = re.compile(r"region ([a-zA-Z.]*):")

### Second step of parsing
r_entrance = re.compile(r"entrance:")
r_path_type = re.compile(r"(state|refill|pickup|conn) ([a-zA-Z.0-9]*):")
r_refill = re.compile(r"refill ([a-zA-Z.=]*)")

### Parse entrance data
r_id = re.compile(r"id:(\d*)")
r_target = re.compile(r"target:([a-zA-Z.]*)")
r_enter = re.compile(r"enter:")

### Others
r_difficulty = re.compile(r"(moki|gorlek|kii|unsafe),")


en_skills = ["Bow", "Grenade", "Flash", "Sentry", "Shuriken", "Spear", "Blaze"]  # Skills that require energy

# Things that require a specific treatment
combat_name = ["BreakWall", "Combat", "Boss"]


difficulty_map = {"moki": 0, "gorlek": 1, "kii": 3, "unsafe": 5}

# Skills that can be used infinitely (note: Regenerate is here because of how the logic is written)
# The energy skills are also there because they are sometimes without a number of uses specified
inf_skills = [
    "Sword",
    "Double Jump",
    "Regenerate",
    "Dash",
    "Bash",
    "Grapple",
    "Glide",
    "Flap",
    "Water Dash",
    "Burrow",
    "Launch",
    "Clean Water",
    "Water Breath",
    "Hammer",
    "free",
    "Bow",
    "Grenade",
    "Flash",
    "Sentry",
    "Shuriken",
    "Spear",
    "Blaze",
]

# Glitches that use resources
energy_glitches = {
    "SentryJump": "SentryJump",
    "SwordSJump": "SwordSJump",
    "HammerSJump": "HammerSJump",
    "SentryBurn": "Sentry",
    "SpearBreak": "Spear",
    "FlashSwap": "Flash",
    "SentrySwap": "Sentry",
    "BlazeSwap": "Blaze",
    "AbilitySwap": "AbilitySwap",
    "RegenJump": "Regenerate",
    "GrenadeJump": "Grenade",
    "GrenadeCancel": "Grenade",
    "BowCancel": "Bow",
    "GrenadeRedirect": "Grenade",
    "SentryRedirect": "Sentry",
    "SpearJump": "Spear",
}

# Glitches to break walls
wall_glitches = {"ShurikenBreak": "shuriken", "SentryBreak": "sentry"}

# Glitches that can be used infinitely (and only use one skill)
inf_glitches = {
    "HammerBreak": "Hammer",
    "LaunchSwap": "Launch",
    "GlideJump": "Glide",
    "CoyoteHammerJump": "Hammer",
    "WallHammerJump": "Hammer",
    "GroundedHammerJump": "Hammer",
    "HammerExtension": "Hammer",
    "Unpopular": "Unpopular",
}

# Glitches that can be used infinitely, and use two skills
other_glitches = {
    "Wavedash": "can_wavedash(s, p)",
    "AerialHammerJump": "can_hammerjump(s, p)",
    "SwordJump": "can_swordjump(s, p)",
    "GlideHammerJump": "can_glidehammerjump(s, p)",
    "GlideBashChain": "can_glidebashchain(s, p)",
    "DoubleJumpBashChain": "can_doublejumpbashchain(s, p)",
    "DashBashChain": "can_dashbashchain(s, p)",
    "LaunchBashChain": "can_launchbashchain(s, p)",
    "PauseFloat": "free",
    "RemoveKillPlane": "free",
}

regions_free = {
    "MarshSpawn",
    "MarshPastOpher",
    "HowlsDen",
    "GladesTown",
    "WindtornRuins",
}  # Regions without requirements on Regenerate/max life


# %% Text initialisations

header = (
    '"""\n'
    "Generated file, do not edit manually.\n\n"
    "See https://github.com/Satisha10/APworld_wotw_extractors for the code.\n"
    "Generated with `extract_rules.py`.\n"
    '"""\n\n\n'
)

imports = (
    "from __future__ import annotations\n\n"
    "from ..RulesFunctions import *\n"
    "from worlds.generic.Rules import add_rule as ar\n\n"
    "from typing import TYPE_CHECKING\n"
    "if TYPE_CHECKING:\n"
    "    from .. import WotWWorld\n\n\n"
)

# %% Helpers


def try_group(regex: re.Pattern[str], text: str, begin=0, end=0) -> str:
    """Return the result for search, sliced between begin and end. Raise an error if no match is found."""
    match = regex.search(text)
    if match is None:
        raise RuntimeError(f"Could not find a match for {text} with {regex.pattern}.")
    if begin is None:
        begin = 0
    if end == 0:
        end = len(match.group()) + 1
    return match.group()[begin:end]


def try_end(regex: re.Pattern[str], text: str) -> int:
    """Return the end position of the match. Raise an error if nomatch is found."""
    match = regex.search(text)
    if match is None:
        raise RuntimeError(f"Could not find a match for {text} with {regex.pattern}.")
    return match.end()


def parse_combat(content: str) -> list[tuple[str, str]]:
    """Parse the combat requirement with the given enemies, return a list to add to the resources."""
    result: list[tuple[str, str]] = []
    enemies = content.split("+")

    for elem in enemies:
        amount = 1
        if elem[1] == "x":
            amount = int(elem[0])
            elem = elem[2:]
        for _ in range(amount):
            if elem != "EnergyRefill":
                result.append(("combat", elem))
    return result


# %% Extractor


class RuleExtractor:
    """Rule extractor. Use the `run` method to parse the data."""

    def __init__(self, is_ut: bool = False):

        self.is_ut = is_ut  # Generate output files for UT, which consist in adding the glitched item.
        suffix = "_ut_glitch" if self.is_ut else ""

        # Moki, Gorlek, Kii and Unsafe rules respectively
        moki = (
            header + imports + f"def set_moki_rules{suffix}(w: WotWWorld):\n"
            '    """Moki (or easy, default) rules."""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        gorlek = header + imports if self.is_ut else ""
        gorlek += (
            f"\n\ndef set_gorlek_rules{suffix}(w: WotWWorld):\n"
            '    """Gorlek (or medium) rules."""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        gorlek_glitch = (
            f"\n\ndef set_gorlek_glitched_rules{suffix}(w: WotWWorld):\n"
            '    """Gorlek (or medium) rules with glitches"""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        kii = (
            f"\n\ndef set_kii_rules{suffix}(w: WotWWorld):\n"
            '    """Kii (or hard) rules"""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        kii_glitch = (
            f"\n\ndef set_kii_glitched_rules{suffix}(w: WotWWorld):\n"
            '    """Kii (or hard) rules with glitches."""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        unsafe = (
            f"\n\ndef set_unsafe_rules{suffix}(w: WotWWorld):\n"
            '    """Unsafe rules."""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )
        unsafe_glitch = (
            f"\n\ndef set_unsafe_glitched_rules{suffix}(w: WotWWorld):\n"
            '    """Unsafe rules with glitches."""\n'
            "    p = w.player\n"
            "    o = w.options\n"
        )

        ### Storing the data to write to the files
        # Store the parsed text for each difficulty
        self.list_rules: list[str] = [moki, gorlek, gorlek_glitch, kii, kii_glitch, unsafe, unsafe_glitch]
        # self.list_rules: list[str, set[str], str]
        # Store the entrance names (for the AP Entrance classes, not the entrance randomization data)
        self.entrances: list[str] = []
        # Contain the refill info per region in a tuple: (life, energy, type)
        self.refills: dict[str, tuple[int, int, int]] = {}
        self.refill_events: list[str] = []  # Store all the names given to the refill events.
        self.doors_map: dict[str, int] = {}  # Mapping from door name to door ID
        self.doors_vanilla: list[tuple[str, str]] = []  # Vanilla connections between the doors
        self.anchor_data: dict[str, tuple[bool, int, int]] = {}  # Anchor data. name: (can_spawn, X, Y).
        self.rule_events: set[str] = set()  # Names of events that occur inside the rules, used to detect quests.
        self.pickups: set[str] = set()  # Names of pickups/locations
        self.quests: set[str] = set()  # Names of quests (pickup + state)
        self.events: set[str] = {  # Event/state names
            "Combat.Ranged",
            "Combat.Aerial",
            "Combat.Dangerous",
            "Combat.Shielded",
            "Combat.Bat",
            "Combat.Sand",
        }

        # Global variables
        self.base_anchor: str | None = None  # Name of the current anchor
        self.target_name: str | None = None  # Name of the targeted anchor/pickup/state accessed by the path.
        # True if the parsed path is a connection between two anchors (used for region requirements).
        self.is_conn = False

        self.glitched = False  # Whether the current path involves glitches
        self.difficulty = 0  # Difficulty of the path
        self.req = ""  # Full requirement
        self.refill_type = ""  # Refill type (L., E., C. or F. for Life,  Energy, Checkpoint, Full)

        self.and_req: list[str] = []  # Stores the requirements form an and chain (i.e. coma separated requirements)
        self.and_skills: list[str] = []  # Store the skills, events from the `and` chain
        # Store the requirements that have their own fonction (some glitches, keys, shops...)
        self.and_other: list[str] = []
        # Store the requirements that involve resources from the `and` chain
        self.and_resource: list[tuple[str, Any]] = []
        self.or_req: list[list[str]] = []  # Stores the requirements from each OR chain

        self.or_skills: list[str] = []
        self.or_resource: list[tuple[str, Any]] = []
        self.or_glitch: list[str] = []

        self.target_area = ""  # Area of the path_name anchor

        self.door_target: str | None = None  # Name of the target door region, used in the enter rules.

    def convert(self, req_text: str) -> None:
        """Convert the data from req into lists, and make the calls to append_rules according to the lists' content."""
        # Reset the global values
        self.and_req = []
        self.or_req = []
        self.or_skills = []
        self.or_resource = []
        self.or_glitch = []
        self.and_resource = []
        self.and_skills = []
        self.and_other = []
        self.target_area = ""

        # Get the difficulty
        req_text = req_text.replace(":", ",")
        match_diff = r_difficulty.search(req_text)
        if match_diff:
            self.difficulty = difficulty_map[match_diff.group(1)]
            self.req = req_text.replace(match_diff.group(1) + ",", "")
        else:
            # print(f"{self.base_anchor} to {self.target_name}: missing difficulty.\nParsed text: {req_text}")
            self.difficulty = 0
            self.req = req_text

        # Get the requirements when entering a new area.
        if self.is_conn and "." in self.target_name:
            dot_position = self.target_name.find(".")
            f_area = self.target_name[:dot_position]  # Extract the name of the target area
            if "." in self.base_anchor:
                dot_position = self.base_anchor.find(".")
                i_area = self.base_anchor[:dot_position]  # Extract the name of the starting area
            else:
                i_area = ""

            # Apply the region requirements if the regions differ, or if exiting a door (in case door rando is used).
            # Skip it for some regions as they don't have any danger requirement.
            if self.is_conn and i_area != f_area and f_area not in regions_free:
                self.target_area = f_area

        conn_name = f"{self.base_anchor} -> {self.target_name}"
        if conn_name not in self.entrances:
            self.entrances.append(conn_name)

        s_req = self.req.split(",")
        for elem in s_req:
            if " OR " in elem:
                self.or_req.append(elem.split(" OR "))
            else:
                self.and_req.append(elem)

        if len(self.or_req) == 0:
            self.parse_and()
            self.append_rule()

        elif len(self.or_req) == 1:  # One `or` chain in the requirements
            self.order_or(self.or_req[0])
            self.handle_or_chain()

        elif len(self.or_req) == 2:  # Two chains of or
            # Swaps the two chains if it is more efficient to split the second chain
            if len(self.or_req[0]) > len(self.or_req[1]):
                self.or_req[0], self.or_req[1] = (self.or_req[1], self.or_req[0])
            self.order_or(self.or_req[1])

            while self.or_req[0]:  # Split the first or chain into the `and` chain
                self.and_req.append(self.or_req[0][-1])
                self.or_req[0].pop()
                self.handle_or_chain()
                self.and_req.pop()  # Remove the added requirement from the `and` chain

    def handle_or_chain(self) -> None:
        """Split the requirements from or_chain and make the calls to append_rule."""
        temp_glitch = self.or_glitch.copy()  # Make a copy, so it is safe to empty the list in this scope
        while temp_glitch:  # If glitches are present, add them one at a time to the `and` chain
            self.and_req.append(temp_glitch[-1])
            temp_glitch.pop()
            self.parse_and()
            self.append_rule(use_or_resource=False, or_glitch_loop=True)
            self.and_req.pop()  # Remove the requirement added above
        if self.or_skills:
            self.parse_and()
            self.append_rule(use_or_resource=False)
        if self.or_resource:
            self.parse_and()
            self.append_rule()

    def write_files(self) -> None:
        """Write the extracted data into output files."""
        # Sort the sets for deterministic results
        events = sorted(self.events)
        quests = sorted(self.quests)

        # Entrances
        ent_txt = header + "entrance_table: list[str] = [\n"
        for entrance in self.entrances:
            ent_txt += f'    "{entrance}",\n'
        ent_txt += "    ]\n"

        # Refills
        ref_txt = header + (
            "refills: dict[str, tuple[int, int, int]] = {  "
            "# key: region name. Tuple: (amount of life bulbs, energy restored, refill type)\n"
        )
        ref_txt += "    # For refill type: 0 is no refill, 1 is Checkpoint, 2 is Full refill.\n"
        for region, info in self.refills.items():
            ref_txt += f'    "{region}": {info},\n'
        ref_txt += "    }\n\nrefill_events: list[str] = [\n"
        for refill_name in self.refill_events:
            ref_txt += f'    "{refill_name}",\n'
        ref_txt += "    ]\n"

        # ERData
        door_txt = header + "doors_vanilla: list[tuple[str, str]] = [  # Vanilla door connections\n"
        for door_tuple in self.doors_vanilla:
            door_txt += f"    {door_tuple},\n"
        door_txt += "    ]\n\n\n"
        door_txt += "doors_map: dict[str, int] = {  # Mapping to door ID\n"
        for door, value in self.doors_map.items():
            door_txt += f'    "{door}": {value},\n'
        door_txt += "    }\n"

        # Regions
        region_txt = (
            header
            + "# key: region name. Tuple: (whether spawning there is allowed, X coordinate, Y coordinate)\n"
            + "region_table: dict[str, tuple[bool, int, int]] = {\n"
        )
        for region, data in self.anchor_data.items():
            region_txt += f'    "{region}": {data},\n'
        region_txt += "    }\n"

        # Quests
        quest_txt = header + "quest_table: list[str] = [\n"
        for quest in quests:
            quest_txt += f'    "{quest}",\n'
        quest_txt += "    ]\n"

        # Events
        event_txt = header + "event_table: list[str] = [\n"
        for event in events:
            event_txt += f'    "{event}",\n'
        event_txt += "    ]\n"

        with open("Events.py", "w") as file:
            file.write(header + event_txt)
            print("The file Events.py has been successfully created.")

        # Write files
        rules_file_name = "RulesUTGlitch.py" if self.is_ut else "Rules.py"
        with open(rules_file_name, "w") as w_file:
            for j in range(7):
                if j == 0 and self.is_ut:  # Moki rules are always there, no need to consider ut_glitch for them
                    continue
                w_file.write(self.list_rules[j])
            print(f"The file `{rules_file_name}` has been successfully created.")
        with open("Entrances.py", "w") as w_file:
            w_file.write(ent_txt)
            print("The file `Entrances.py` has been successfully created.")
        with open("Refills.py", "w") as w_file:
            w_file.write(ref_txt)
            print("The file `Refills.py` has been successfully created.")
        with open("ERData.py", "w") as w_file:
            w_file.write(door_txt)
            print("The file `ERData.py` has been successfully created.")
        with open("Regions.py", "w") as file:
            file.write(region_txt)
            print("The file Regions.py has been successfully created.")
        with open("Quests.py", "w") as file:
            file.write(region_txt)
            print("The file Quests.py has been successfully created.")
        with open("Events.py", "w") as file:
            file.write(region_txt)
            print("The file Events.py has been successfully created.")

    def parse_and(self) -> None:
        """Parse the list of requirements in the `and` chain, and put the processed information in the `and` lists."""
        # Reset the global values
        self.glitched = False
        self.and_skills = []  # Stores inf_skills
        self.and_resource = []
        self.and_other = []

        for requirement in self.and_req:
            if "=" in requirement:
                elem, value = requirement.split("=")  # elem: type of path ; value: value associated
            else:
                if requirement in name_convert:
                    requirement = name_convert[requirement]
                elem = requirement
                value = "1"

            # Handle the glitches
            if elem in other_glitches:  # Glitches that use a function
                self.glitched = True
                self.and_other.append(elem)
            elif elem in inf_glitches:  # Glitches that can be used infinitely and only use one skill
                self.glitched = True
                current_req = inf_glitches[elem]
                if current_req not in self.and_skills and current_req != "free":
                    self.and_skills.append(current_req)
            elif elem in energy_glitches:
                self.glitched = True
                self.and_resource.append(("energy", (energy_glitches[elem], int(value))))
            elif elem in wall_glitches:
                self.glitched = True
                self.and_resource.append(("wall", (wall_glitches[elem], int(value))))

            # Check on requirement and not on elem to catch the energy skills without the =
            elif requirement in inf_skills:
                if requirement not in self.and_skills and requirement != "free":
                    self.and_skills.append(requirement)
            elif elem in en_skills:
                self.and_resource.append(("energy", (elem, int(value))))
            elif elem == "Damage":
                self.and_resource.append(("db", int(value)))
            elif elem in ("BreakWall", "Boss"):
                self.and_resource.append(("wall", (elem, int(value))))
            elif (
                "Keystone=" in requirement
                or "Ore=" in requirement
                or "SpiritLight=" in requirement
                or "Danger=" in requirement
            ):  # Case of a keystone door, or spirit light, or ore, or danger value
                self.and_other.append(requirement)
            elif elem == "Combat":
                self.and_resource += parse_combat(value)
            else:  # Case of an event
                self.rule_events.add(elem)
                if elem in self.pickups:  # Quests are both events and pickups
                    self.quests.add(elem)
                self.and_skills.append(elem)

    def order_or(self, or_chain: list[str]) -> None:
        """Parse the list of requirements in the `or` chain, and categorize them between skills and resources."""
        self.or_skills = []  # Store inf_skills (skills that don't require energy to use)
        self.or_glitch = []  # Store the glitches
        self.or_resource = []  # Store requirements that need resources

        for requirement in or_chain:
            if "=" in requirement:
                elem, value = requirement.split("=")  # elem: type of path ; value: value associated
            else:
                if requirement in name_convert:
                    requirement = name_convert[requirement]
                elem = requirement
                value = 0

            # Find the glitches (not parsed here)
            if elem in other_glitches or elem in inf_glitches or elem in energy_glitches or elem in wall_glitches:
                self.or_glitch.append(requirement)

            # Check on requirement and not on elem to catch the energy skills without the =
            elif requirement in inf_skills:
                if requirement not in self.and_skills and requirement != "free":
                    self.or_skills.append(requirement)
            elif elem in en_skills:
                self.or_resource.append(("energy", (elem, int(value))))
            elif elem == "Damage":
                self.or_resource.append(("db", int(value)))
            elif elem in ("BreakWall", "Boss"):
                self.or_resource.append(("wall", (elem, int(value))))
            elif elem == "Combat":
                self.or_resource += parse_combat(value)
            else:  # Case of an event
                self.rule_events.add(elem)
                if elem in self.pickups:  # Quests are both events and pickups
                    self.quests.add(elem)
                self.or_skills.append(elem)
            # Keystone, Ore and Spirit Light never appear in an `or` chain

    def append_rule(self, use_or_resource: bool = True, or_glitch_loop: bool = False) -> None:
        """
        Add the text to the rules list.

        When use_or_resource is set to False, only the resources from the `and` chain are used.
        This happens when looping through or_glitch or using or_skills.

        or_glitch_loop indicates that it is looping through the glitches of the or chain. As such, it will exclude
        anything else from an or chain (i.e. or_resource and or_skills)
        """
        start_txt = f'    ar(w.get_entrance("{self.base_anchor} -> {self.target_name}"), lambda s: '
        req_txt = ""

        if self.is_ut:
            self.and_skills.append("UTGlitch")

        if self.and_skills:
            temp_txt = ""
            if len(self.and_skills) == 1:
                temp_txt = f's.has("{self.and_skills[0]}", p)'
            else:
                for elem in self.and_skills:
                    if temp_txt:
                        temp_txt += f', "{elem}"'
                    else:
                        temp_txt += f's.has_all(("{elem}"'
                temp_txt += "), p)"
            if req_txt:
                req_txt += " and " + temp_txt
            else:
                req_txt += temp_txt

        if self.and_other:
            for elem in self.and_other:
                temp_txt = ""
                if "Keystone=" in elem:
                    if self.target_name != "MidnightBurrows.Teleporter":
                        temp_txt = f'can_open_door("{self.target_name}", s, p, w)'
                elif "=" in elem:
                    req_name, amount = elem.split("=")
                    amount = int(amount)
                    if req_name == "SpiritLight":
                        if amount == 1200:  # Case of a shop item
                            temp_txt = "can_buy_shop(s, p)"
                        else:  # Case of a map from Lupo
                            temp_txt = "can_buy_map(s, p)"
                    elif req_name == "Ore":
                        temp_txt = f's.count("Gorlek Ore", p) >= {amount}'
                    elif req_name == "Danger":
                        temp_txt = f"has_enough_max_life(s, p, o, {amount})"
                    else:
                        raise ValueError(f"Invalid input: {elem}")
                elif elem in other_glitches:
                    temp_txt = other_glitches[elem]
                else:
                    raise ValueError(f"Invalid input: {elem}")
                if req_txt and temp_txt:
                    req_txt += " and " + temp_txt
                else:
                    req_txt += temp_txt

        if self.or_skills and not use_or_resource and not or_glitch_loop:
            temp_txt = ""
            if len(self.or_skills) == 1:
                temp_txt = f's.has("{self.or_skills[0]}", p)'
            else:
                for elem in self.or_skills:
                    if temp_txt:
                        temp_txt += f', "{elem}"'
                    else:
                        temp_txt += f's.has_any(("{elem}"'
                temp_txt += "), p)"
            if req_txt:
                req_txt += " and " + temp_txt
            else:
                req_txt += temp_txt

        if self.target_area:  # Entering a new area: check that it can be entered
            if req_txt:
                req_txt += " and " + f's.has("danger_{self.target_area}", p)'
            else:
                req_txt += f's.has("danger_{self.target_area}", p)'

        if use_or_resource:
            used_or_res = self.or_resource
        else:
            used_or_res = []
        if self.and_resource or used_or_res:
            temp_txt = (
                f'has_enough_resources({self.and_resource}, {used_or_res}, "{self.base_anchor}", s, w, '
                f"{bool(self.difficulty == 0)})"
            )
            if req_txt:
                req_txt += " and " + temp_txt
            else:
                req_txt += temp_txt

        if req_txt:
            tot_txt = start_txt + req_txt + ', "or")\n'
        else:
            tot_txt = start_txt + 'True, "or")\n'

        if self.glitched:
            difficulty_index = self.difficulty + 1
        else:
            difficulty_index = self.difficulty

        self.list_rules[difficulty_index] += tot_txt

    def create_entrance_rules(self) -> None:
        """Add to list_rules and the entrances some connection rules for the doors."""
        dot_position = self.base_anchor.find(".")
        area = self.base_anchor[:dot_position]  # Extract the name of the area
        # Link the door to the anchor (the connection from anchor to door can have a rule and is done in append_rule)
        # Also check for the region requirements when exiting a door
        if area in regions_free:
            self.list_rules[0] += (
                f'    ar(w.get_entrance("{self.base_anchor} (Door) -> {self.base_anchor}"), lambda s: True, "or")\n'
            )
        else:
            self.list_rules[0] += (
                f'    ar(w.get_entrance("{self.base_anchor} (Door) -> {self.base_anchor}"), '
                f'lambda s: s.has("danger_{area}", p), "or")\n'
            )
        self.entrances.append(f"{self.base_anchor} (Door) -> {self.base_anchor}")

    def run(self) -> None:
        """Execute the main loop for the extractor, which will create the files at the end."""
        with open("./paths.wotwl", "r") as file:
            source_text = file.readlines()

        stack: list[str] = []

        for i, line in enumerate(source_text):  # Line number is only used for debug
            # TODO reset important variables (anchor...)
            self.base_anchor = None
            self.target_name = None
            self.refill_type = None
            self.is_conn = False
            # Parse the line text
            comment_match = r_comment.search(line)  # Remove the comments
            if comment_match:
                line = line[: comment_match.start()]
            trailing_match = r_trailing.search(line)  # Remove the trailing spaces
            if trailing_match:
                line = line[: trailing_match.start()]
            if line == "":
                continue

            match_indent = r_indent.match(line)  # Count the indents
            if match_indent is None:
                indent = 0
            else:
                if match_indent.end() % 2 != 0:
                    print(f"Line {i}: odd number of spaces for indentation.")
                indent = (match_indent.end() + 1) // 2
                line = line[match_indent.end() :]  # Remove the indents from the text

            stack = stack[:indent]  # Remove data after the current indent level
            if line[-1] == ":":  # Indentation on next step, don't parse the data
                if len(stack) < indent:
                    print(
                        f"Line {i}: multiple indentations at once. "
                        f"Expected at most {len(stack)}, found {indent} indentations."
                    )
                for _ in range(indent - len(stack)):  # Fill with empty strings
                    stack.append("")

                stack.append(line)

            else:  # Parse data
                full_text = "".join(stack) + line
                # Remove spaces next to colons and commas
                full_text = re.sub(" *: *", ":", full_text)
                full_text = re.sub(" *, *", ",", full_text)

                # First step: look for requirement, anchor or region and remove it for the next step
                match_req = r_requirement.search(full_text)
                match_region = r_region.search(full_text)
                match_anchor_coord = r_anchor_coord.search(full_text)
                match_anchor = r_anchor.search(full_text)

                if match_req:
                    self.base_anchor = "Menu"
                    self.target_name = match_req.group(1)
                    sec_text = full_text[match_req.end() :]
                elif match_region:
                    self.base_anchor = "Menu"
                    self.target_name = f"danger_{match_region.group(1)}"
                    self.is_conn = True
                    sec_text = full_text[match_region.end() :]
                elif match_anchor:
                    self.base_anchor = match_anchor.group(1)
                    if match_anchor_coord:
                        anchor_data = (True, match_anchor_coord.group(2), match_anchor_coord.group(3))
                    else:
                        anchor_data = (False, 0, 0)
                    if self.base_anchor not in self.anchor_data:
                        self.anchor_data.setdefault(self.base_anchor, anchor_data)
                    if self.base_anchor not in self.refills:
                        self.refills.setdefault(self.base_anchor, (0, 0, 0))
                    sec_text = full_text[match_anchor.end() :]
                else:
                    raise ValueError(
                        f"Failed to parse line {i}: could not detect a 'requirement', 'region' or 'anchor' keyword.\n"
                        f"Parsed text:\n{full_text}"
                    )

                # Second step:
                match_path_type = r_path_type.search(sec_text)
                match_entrance = r_entrance.search(sec_text)
                match_refill = r_refill.search(sec_text)

                if not match_entrance:
                    self.door_target = None  # Reset the door target data only when the 'entrance' clause is over.

                if sec_text == "nospawn" or "tprestriction" in sec_text:
                    self.anchor_data[self.base_anchor] = (False, 0, 0)
                    continue
                elif match_entrance:
                    entrance_text = sec_text[match_entrance.end() :]
                    match_id = r_id.search(entrance_text)
                    match_target = r_target.search(entrance_text)
                    match_enter = r_enter.search(entrance_text)
                    if match_enter:
                        if self.door_target is None:
                            raise ValueError(
                                f"Line {i} (while parsing the entrance): the 'enter' clause was added before "
                                f"'target' was defined.\n"
                                f"Parsed text:\n{full_text}\n"
                                f"Entrance text:\n{entrance_text}"
                            )
                        self.target_name = self.door_target
                        self.convert(entrance_text[match_enter.end() :])
                        continue
                    if match_id:
                        self.doors_map.setdefault(self.base_anchor + " (Door)", match_id.group(1))
                        continue
                    if match_target:
                        self.doors_vanilla.append((self.base_anchor + " (Door)", match_target.group(1) + " (Door)"))
                        self.door_target = match_target.group(1) + " (Door)"  # TODO Check right name
                        continue
                    raise ValueError(
                        f"Line {i}: could not find 'id', 'target' or 'enter' keyword while parsing the entrance.\n"
                        f"Parsed text:\n{full_text}\n"
                        f"Entrance text:\n{entrance_text}\n"
                        f"Stack: {stack}"
                    )
                elif match_refill:  # TODO Prefix not applied
                    refill_data = match_refill.group(1).split("=")
                    if len(refill_data) == 1:
                        refill_type, refill_value = refill_data[0], 0
                    else:
                        refill_type, refill_value = refill_data

                    current = self.refills[self.base_anchor]
                    if refill_type == "Life":
                        if current[0] == 0:
                            self.refills.update({self.base_anchor: (refill_value, current[1], current[2])})
                            self.refill_events.append(f"L.{self.base_anchor}")
                        self.refill_type = "L."  # TODO Rename (refill_prefix ?)
                    elif refill_type == "Energy":
                        if current[1] == 0:
                            self.refills.update({self.base_anchor: (current[0], refill_value, current[2])})
                            self.refill_events.append(f"E.{self.base_anchor}")
                        self.refill_type = "E."
                    elif refill_type == "Checkpoint":
                        self.refills.update({self.base_anchor: (current[0], current[1], 1)})
                        self.refill_events.append(f"C.{self.base_anchor}")
                        self.refill_type = "C."
                    elif refill_type == "Full":
                        self.refills.update({self.base_anchor: (current[0], current[1], 2)})
                        self.refill_events.append(f"F.{self.base_anchor}")
                        self.refill_type = "F."
                    else:
                        raise ValueError(
                            f"{refill_type} is not a valid refill type (at line {i}).\n"
                            f"Parsed text:\n{full_text}\n"
                            f"Second step text:\n{sec_text}"
                        )

                    self.target_name = self.refill_type + self.base_anchor

                    if match_refill.end() == len(sec_text):  # No colon at the end: free refill
                        req_text = "free"
                    else:
                        req_text = sec_text[match_refill.end() :]
                    self.convert(req_text)
                    continue

                elif match_path_type:
                    path_type = match_path_type.group(1)
                    self.target_name = match_path_type.group(2)
                    if path_type == "pickup":
                        self.pickups.add(self.target_name)
                        # For quest items: they should be in both pickups and quests
                        if self.target_name in self.rule_events:
                            self.quests.add(self.target_name)
                    elif path_type == "state":
                        self.events.add(self.target_name)

                    self.is_conn = bool(match_path_type.group(1) == "conn")
                    self.convert(sec_text[match_path_type.end() :])
                    continue
                elif (
                    self.base_anchor and self.target_name
                ):  # Parse the remaining path instead if anchor + path_type defined
                    self.convert(sec_text)
                    continue

                raise ValueError(
                    f"Line {i}: could not parse the type of path during the second step.\n"
                    f"Parsed text:\n{full_text}\n"
                    f"Second step text:\n{sec_text}"
                )

        self.write_files()


def generate_rules(is_ut=False):
    """Generate the extracted files by running a RuleExtractor instance."""
    extractor = RuleExtractor(is_ut=is_ut)
    extractor.run()


generate_rules()
