"""Pilot V2 script (ADR 0011): the story of Resident 083 with the rules behind it. Final wording awaits the user's approval.

Same format as resident_083.py, which stays the baseline. Sentences that do not change are taken from there.
"""
from .beats import INFERRED, OBSERVED
from .resident_083 import (  # noqa: F401  (read by story.narrative)
    CAST, DATABASE, DRAMATIZED, FIFTH, FIRST, GIVER, HERO, LAST, LAST_TAKER, MINOR_ROLES, NOT_USED, RIVAL, RUN_ID, SCENARIO, SECOND_GIVER, SEED, START, THUMBNAILS,
)  # fmt: skip
from .resident_083 import SCENES as V1

QUESTION = "QUESTION"
MINOR = ("npc-051", "npc-063", "npc-035")
MINOR_ROLES = [*MINOR_ROLES, ("npc-035", "Đi tới cùng suối đầu tiên; lời kể không nêu tên", [77118])]
HOUR, END = 76832, 109720  # needs of the hour in which 083 starts looking for water; last event of 083
FULLER = 25 * 64 + 54  # a spring further away that holds more
HEADING = ("Why Did This Islander Collapse on a Spring That Still Had Water?", "Sao cư dân đảo này lại gục trên một ô suối vẫn còn nước?")


def scene(source: int, view: str, sound: str, **changes) -> dict:
    return V1[source - 1] | {"view": view, "sound": sound} | changes


SCENES = [
    scene(1, "Character View với vùng sáng quanh 083, rồi World View", "Gió nhẹ. Lặng nửa giây sau câu hỏi.", sentences=[
        *V1[0]["sentences"][:2],
        ("Why can't 083 take it?", "Điều gì khiến 083 không lấy được chỗ nước đó?", QUESTION, []),
    ]),
    scene(2, "World View, rồi Character View với biểu đồ máu", "Sóng và gió của toàn đảo.", sentences=[
        V1[1]["sentences"][0],
        ("They follow fixed rules.", "Họ hành động theo luật cố định.", INFERRED, [("fixed_rules",), ("fact", 85, "kind", "action_completed")]),
        ("On day {day}, 083 has {health} health and carries no water.", "Ngày thứ {day}, 083 còn {health} máu và không mang theo chút nước nào.", OBSERVED,
         [("day", "day", HOUR), ("value", "health", HOUR, "after.npc-083.needs.health"), ("fact", START, "before.npc-083.inventory.water", 0)]),
    ], focus=HOUR, screen=("{hero} · Health {health} · Water {water}", "{hero} · Máu {health} · Nước {water}",
                           [("resident", "hero", HERO), ("value", "health", HOUR, "after.npc-083.needs.health"), ("value", "water", START, "before.npc-083.inventory.water")])),
    scene(3, "Evidence View: heatmap nước, hai suối được so sánh, rồi đường đi", "Bước chân trên cỏ; tiếng nước cạn khi số về 0.", title="Gần nhất, không phải nhiều nhất", sentences=[
        ("A spring {s1} steps away holds {u1} units. Another, {s2} steps away, holds {u2}.", "Một suối cách {s1} bước có {u1} đơn vị. Một suối khác, cách {s2} bước, có {u2}.", OBSERVED,
         [("steps", "s1", HERO, 460, FIRST, HOUR), ("units", "u1", FIRST, HOUR), ("steps", "s2", HERO, 460, FULLER, HOUR), ("units", "u2", FULLER, HOUR)]),
        ("The rule: go to the nearest spring with water, not the fullest.", "Luật là: đi tới suối gần nhất còn nước, không phải suối nhiều nước nhất.", INFERRED,
         [("act", START, HERO, "MOVE", None, "water"), ("fact", START, "action.target_tile", FIRST), ("nearest_not_fullest", START)]),
        ("{n} others head there too.", "Có {n} cư dân khác cũng đi tới đó.", OBSERVED, [("heading_there", "n", FIRST, 77134, ("npc-051", "npc-035"))]),
        ("One of them empties it first.", "Một trong số họ lấy cạn trước.", OBSERVED, [("takes_last", 77134, "npc-051", FIRST), ("before", START, 77033, 77134)]),
    ], visual="Bản đồ tối đi, mỗi ô suối có màu theo lượng nước. Hai suối được ghi khoảng cách và số đơn vị. Sau đó 083 đi về suối gần.", camera="Khung đủ rộng để thấy cả hai suối, rồi lại gần suối thứ nhất."),
    scene(4, "Character View với vết đường đã đi, ba nhịp", "Cùng tiếng nước cạn ở mỗi nhịp, thưa dần.", sentences=[
        *V1[3]["sentences"][:2],
        ("A {n4}. Emptied.", "Suối thứ {n4}. Bị lấy cạn.", INFERRED, [("goal_number", "n4", START, 77786), ("redirected", 77377, 77762, 77786), ("takes_last", 78150, GIVER, 1398)]),
    ]),
    scene(5, "Character View với vết đường đã đi", "Tiếng nước cạn lần cuối, rồi lặng.", sentences=[
        V1[4]["sentences"][0],
        ("Drained that same hour.", "Bị lấy cạn ngay trong giờ đó.", OBSERVED, [("takes_last", 78523, RIVAL, FIFTH), ("same_hour", 78509, 78523)]),
    ]),
    scene(6, "Character View với biểu đồ khát và máu, rồi biểu tượng hành động", "Tiếng cỏ khi nằm xuống; sau đó chỉ còn gió.", sentences=[
        ("High thirst drains its health.", "Khát cao làm máu của nó giảm dần.", INFERRED, [("thirst_drains", 78603, HERO)]),
        V1[5]["sentences"][0],
        ("Now it cannot walk or gather.", "Giờ nó không thể đi hay thu thập.", INFERRED, V1[5]["sentences"][1][3]),
    ]),
    scene(7, "Character View", "Một giọt nước khi món quà được ghi nhận; bước chân khi 083 đi lại.", title="Đứng dậy", sentences=[
        ("{giver} gives it {units} unit of water.", "{giver} đưa cho nó {units} đơn vị nước.", OBSERVED, [("resident", "giver", GIVER), ("act", 80312, GIVER, "GIFT", HERO, "water"), ("received", "units", 80312, HERO)]),
        ("It recovers, collapses, and recovers again.", "Nó hồi phục, gục xuống, rồi lại hồi phục.", OBSERVED, [("heals", 80574, HERO), ("collapse", 81203, HERO), ("heals", 81395, HERO), ("before", 80312, 80574, 81203, 81395)]),
    ], visual="Một chấm nước chuyển từ 030 sang 083. 083 đứng lên, đi tiếp, gục rồi lại đứng lên; đoạn này tua nhanh.", camera="Trung cảnh đứng yên, sau đó bám theo 083."),
    scene(10, "Character View với vùng sáng quanh 083 và giọt nước còn lại", "Gió. Lặng ngay trước câu trả lời. Tiếng nước cạn khi 060 lấy nước.", title="Câu trả lời", sentences=[
        V1[9]["sentences"][0],
        ("Before it gathers any, its health is {health}.", "Khi chưa kịp lấy chút nào, máu của nó về {health}.", OBSERVED, [("before", 82121, 82140), ("collapse", 82140, HERO), ("value", "health", 82140, "after.npc-083.needs.health")]),
        ("To drink this water, it must first gather it. A collapsed resident cannot.", "Để uống nước này, nó phải thu thập trước. Cư dân đã gục thì không thể.", INFERRED,
         [("drinks_own_water", 81294, HERO), ("cannot_walk_or_gather", HERO, 504, 720)]),
        ("Someone else takes the last unit.", "Một cư dân khác lấy đơn vị cuối cùng.", OBSERVED, [("takes_last", 82199, LAST_TAKER, LAST), ("same_hour", 82140, 82199)]),
    ]),
    scene(11, "Character View với biểu đồ đói, khát, máu", "Một giọt nước; gió giữ nguyên.", title="Vì sao nước không đủ", sentences=[
        ("Later, {helper} gives it water.", "Về sau, {helper} đưa nước cho nó.", OBSERVED, [("before", 82140, 99256), ("resident", "helper", SECOND_GIVER), ("act", 99256, SECOND_GIVER, "GIFT", HERO, "water")]),
        ("It drinks, but rest heals only when hunger and thirst are both low.", "Nó uống, nhưng nghỉ ngơi chỉ hồi máu khi cả đói và khát đều thấp.", INFERRED,
         [("act", 99363, HERO, "DRINK"), ("before", 99256, 99363, 99464), ("rest_blocked_by", 99464, HERO, "hunger")]),
    ]),
    {
        "title": "Không chỉ 083", "view": "Analysis View: bản đồ mọi lần gục", "sound": "Âm thanh toàn đảo, nhỏ. Không có tiếng cho từng lần gục.",
        "sentences": [
            ("By day {day}, {people} residents have collapsed, {times} times in all.", "Tới ngày thứ {day}, đã có {people} cư dân gục, tổng cộng {times} lần.", OBSERVED, [("collapse_count", "times", "people", None), ("day", "day", 107385)]),
            ("In {stocked} cases, food or water lay beneath them at that moment.", "Trong {stocked} lần, ngay lúc gục, ô bên dưới có thức ăn hoặc nước.", OBSERVED, [("collapse_count", None, None, "stocked")]),
        ],
        "focus": 82140, "place": None,
        "visual": "Toàn đảo, 30 ngày tua nhanh. Mỗi lần gục để lại một dấu tại đúng ô. Sau đó các lần gục trên ô có thức ăn hoặc nước đổi sang màu xanh.",
        "camera": "Toàn cảnh, đứng yên để người xem đọc bản đồ.",
        "screen": ("{times} collapses · {people} residents · {stocked} on food or water", "{times} lần gục · {people} cư dân · {stocked} lần trên thức ăn hoặc nước", [("collapse_count", "times", "people", "stocked")]),
    },
    scene(12, "World View với heatmap nước", "Sóng và gió nhỏ dần; lặng một giây sau câu hỏi cuối.", sentences=[
        ("On day {day}, 083 is still down.", "Ngày thứ {day}, 083 vẫn chưa đứng dậy.", OBSERVED, [("day", "day", END), ("run_ends", END), ("steady", HERO, "health", 0, 504, 720)]),
        ("The springs still hold {water} units of water, and {full} are full.", "Các suối vẫn còn {water} đơn vị nước, và {full} suối đang đầy.", OBSERVED, [("island", "water", "water", END), ("full_tiles", "full", "water", END)]),
        ("What would happen if residents looked for fuller springs instead?", "Điều gì sẽ xảy ra nếu cư dân tìm những suối nhiều nước hơn?", QUESTION, []),
    ], visual="083 nằm yên. Kéo lên toàn đảo: heatmap cho thấy suối đầy và suối cạn. Câu hỏi cuối có nhãn chưa thử nghiệm.", screen=("UNTESTED QUESTION", "CÂU HỎI CHƯA THỬ NGHIỆM", [], QUESTION)),
]  # fmt: skip

TITLES = [(*HEADING, "Tiêu đề người dùng đã chọn. Không gọi NPC là AI, không gán giới tính.", [82140])]
