"""Proposal for a second script of the pilot (ADR 0011): the approved story with an analysis layer. NOT approved for production.

Same format as resident_083.py. Scenes that do not change are taken from there.
"""
from .beats import INFERRED, OBSERVED
from .resident_083 import (  # noqa: F401  (read by story.narrative)
    CAST, DATABASE, DRAMATIZED, FIFTH, FIRST, GIVER, HERO, LAST, LAST_TAKER, MINOR, MINOR_ROLES, NOT_USED, RIVAL, RUN_ID, SCENARIO, SECOND_GIVER, SEED, START, THUMBNAILS,
)  # fmt: skip
from .resident_083 import SCENES as V1

QUESTION = "QUESTION"
END = 109720
HEADING = ("Why Did This Islander Collapse on a Spring That Still Had Water? (proposal, not approved)", "Sao cư dân đảo này lại gục trên một ô suối vẫn còn nước? (đề xuất, chưa duyệt)")


def scene(source: int, view: str, sound: str, **changes) -> dict:
    return V1[source - 1] | {"view": view, "sound": sound} | changes


SCENES = [
    scene(1, "Character View, rồi World View", "Gió nhẹ, một giọt nước. Lặng nửa giây sau câu hỏi.", sentences=[
        *V1[0]["sentences"][:2],
        ("Why can't it take it?", "Điều gì khiến nó không lấy được chỗ nước đó?", QUESTION, []),
    ]),
    scene(2, "World View, rồi Character View", "Tiếng sóng và gió của toàn đảo; lắng xuống khi máy tới gần 083."),
    scene(3, "Evidence View: đường đi tới suối gần nhất, số đơn vị trên từng suối quanh đó", "Bước chân trên cỏ; tiếng nước cạn khi số về 0.", title="Luật chọn suối", sentences=[
        ("Its rule: go to the nearest spring with water, not the fullest.", "Luật của nó: đi tới suối gần nhất còn nước, không phải suối nhiều nước nhất.", INFERRED,
         [("act", START, HERO, "MOVE", None, "water"), ("nearest_not_fullest", START)]),
        V1[2]["sentences"][1],
    ]),
    scene(4, "Character View, ba nhịp", "Cùng tiếng nước cạn ở mỗi nhịp, thưa dần. Không nhạc."),
    scene(5, "Character View", "Tiếng nước cạn lần cuối, rồi lặng."),
    scene(6, "Character View với biểu tượng hành động", "Tiếng cỏ khi nằm xuống; sau đó chỉ còn gió."),
    scene(7, "Character View", "Một giọt nước khi món quà được ghi nhận; bước chân khi 083 đi lại.", title="Đứng dậy", sentences=[
        ("{hours} hours on, {giver} gives it {units} unit of water.", "Thêm {hours} giờ nữa, {giver} đưa cho nó {units} đơn vị nước.", OBSERVED,
         [("hours", "hours", 78810, 80312), ("resident", "giver", GIVER), ("act", 80312, GIVER, "GIFT", HERO, "water"), ("received", "units", 80312, HERO)]),
        ("It drinks, rests, and walks again.", "Nó uống, nghỉ, rồi đi lại được.", OBSERVED,
         [("act", 80472, HERO, "DRINK"), ("heals", 80574, HERO), ("act", 80677, HERO, "MOVE", None, "water"), ("before", 80312, 80472, 80574, 80677)]),
        ("It collapses and recovers once more.", "Nó gục và đứng dậy thêm một lần nữa.", OBSERVED, [("collapse", 81203, HERO), ("heals", 81395, HERO), ("before", 80677, 81203, 81395)]),
    ], visual="Một chấm nước chuyển từ 030 sang 083. 083 đứng lên và bước đi. Lần gục thứ hai tua nhanh, thanh máu về 0 rồi nhích lên.", camera="Trung cảnh đứng yên, sau đó bám theo 083."),
    scene(10, "Character View, rồi Evidence View: biểu tượng thu thập bị khóa trên ô có 1 đơn vị nước", "Gió. Lặng ngay trước câu trả lời. Tiếng nước cạn khi 060 lấy nước.", title="Câu trả lời", sentences=[
        V1[9]["sentences"][0],
        ("Before it gathers any, its health is {health}.", "Khi chưa kịp lấy chút nào, máu của nó về {health}.", OBSERVED, [("before", 82121, 82140), ("collapse", 82140, HERO), ("value", "health", 82140, "after.npc-083.needs.health")]),
        ("A collapsed resident cannot gather.", "Cư dân đã gục không thể thu thập.", INFERRED, [("cannot_walk_or_gather", HERO, 503, 720), ("at", HERO, 503, LAST), ("at", HERO, 720, LAST)]),
        V1[9]["sentences"][2],
    ]),
    scene(11, "Character View với thanh đói, khát, máu", "Một giọt nước; sau đó giữ nguyên gió, không tăng kịch tính.", title="Vì sao nước không đủ", sentences=[
        ("Later, {helper} gives it {units} unit of water.", "Về sau, {helper} đưa cho nó {units} đơn vị nước.", OBSERVED,
         [("before", 82140, 99256), ("resident", "helper", SECOND_GIVER), ("act", 99256, SECOND_GIVER, "GIFT", HERO, "water"), ("received", "units", 99256, HERO)]),
        ("It drinks, but rest heals only when hunger and thirst are both low.", "Nó uống, nhưng nghỉ ngơi chỉ hồi máu khi cả đói và khát đều thấp.", INFERRED,
         [("act", 99363, HERO, "DRINK"), ("before", 99256, 99363, 99464), ("rest_blocked_by", 99464, HERO, "hunger")]),
    ]),
    {
        "title": "Không chỉ 083", "view": "Analysis View: bản đồ các ô nơi cư dân gục, rồi heatmap nước", "sound": "Âm thanh toàn đảo quay lại, nhỏ. Không có tiếng cho từng lần gục.",
        "sentences": [
            ("In this run, residents collapse {all} times.", "Trong run này, cư dân gục {all} lần.", OBSERVED, [("figure", "all", "summary.collapses", END)]),
            ("In {stocked} cases, the ground beneath held food or water at some point.", "Trong {stocked} lần đó, ô họ nằm từng có thức ăn hoặc nước.", OBSERVED, [("figure", "stocked", "summary.ever_on_stocked_tile_while_down", END)]),
        ],
        "focus": END, "place": None,
        "visual": "Toàn đảo. Các vị trí gục hiện dần theo thời gian đã ghi nhận; những vị trí có tồn kho đổi màu.",
        "camera": "Toàn cảnh, đứng yên để người xem đọc bản đồ.",
        "screen": ("{all} collapses · {stocked} on food or water", "{all} lần gục · {stocked} lần trên thức ăn hoặc nước", [("figure", "all", "summary.collapses", END), ("figure", "stocked", "summary.ever_on_stocked_tile_while_down", END)]),
    },
    scene(12, "World View với heatmap nước, rồi Before/After ở câu hỏi cuối (ghi rõ: chưa thử nghiệm)", "Sóng và gió nhỏ dần; lặng một giây sau câu hỏi cuối.", sentences=[
        ("On day {day}, 083 is still down.", "Ngày thứ {day}, 083 vẫn nằm đó.", OBSERVED, [("day", "day", END), ("run_ends", END), ("steady", HERO, "health", 0, 503, 720), ("at", HERO, 720, LAST)]),
        ("The island holds {water} units of water, and {full} springs are full.", "Hòn đảo vẫn còn {water} đơn vị nước, và {full} ô suối đầy.", OBSERVED,
         [("island", "water", "water", END), ("figure", "full", "final_stock.water.full_tiles", END)]),
        ("What would change if residents looked for the fullest spring instead?", "Điều gì sẽ khác nếu cư dân tìm suối nhiều nước nhất, chứ không phải suối gần nhất?", QUESTION, []),
    ], visual="083 nằm yên. Kéo lên toàn đảo: ô suối càng nhiều nước càng sáng; vùng quanh 083 gần như tối. Câu hỏi cuối hiện trên bản đồ với chữ UNTESTED."),
]  # fmt: skip

TITLES = [
    ("Why Did This Islander Collapse on a Spring That Still Had Water?", "Sao cư dân đảo này lại gục trên một ô suối vẫn còn nước?", "Tiêu đề chính người dùng đã chọn. Không gọi NPC là AI, không gán giới tính.", [82140]),
    ("Why Couldn't 083 Take the Water?", "Vì sao 083 không lấy được nước?", "Nêu thẳng câu hỏi trung tâm; video trả lời ở cảnh 8.", [82140, 82199]),
]
