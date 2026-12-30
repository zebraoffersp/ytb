"""VS2 script: Resident 083, run balanced-p100-s2026. Templates only; every number and name comes from a check in proof.py.

Sentence: (English template, Vietnamese template, classification, checks).
"""
from .beats import INFERRED, OBSERVED

DRAMATIZED = "DRAMATIZED"
DATABASE = "balanced-p100-s2026.db"
RUN_ID = "eaa37ae7-1815-4443-91d0-c501b6c3867a"
SCENARIO, SEED = "island-balanced-v1", 2026
HERO, GIVER, SECOND_GIVER, RIVAL, LAST_TAKER = "npc-083", "npc-030", "npc-086", "npc-097", "npc-060"
MINOR = ("npc-051", "npc-063")

# Springs, as tile = y * 64 + x
FIRST, SECOND, THIRD, FOURTH, FIFTH, LAST = 884, 754, 1266, 1398, 1462, 1077
START = 76856  # 083 starts looking for water, tick 461

CAST = [
    (HERO, "Tâm điểm", "Mọi cảnh.", [76856, 78810, 80574, 82140, 109720]),
    (GIVER, "Người lấy phần cuối của suối thứ tư, rồi tặng nước", "Hai việc cách nhau 12 giờ. Dữ liệu không cho biết lý do, nên lời kể chỉ nêu cả hai sự kiện.", [78150, 80312]),
    (RIVAL, "Người lấy phần cuối của suối thứ năm và của hai suối khác mà 083 đang đi tới", "Không có chủ đích nào được ghi nhận; đây là cạnh tranh tài nguyên.", [78523, 80692, 81511]),
    (LAST_TAKER, "Người lấy phần cuối của suối thứ ba và của ô suối nơi 083 gục", "Như trên.", [77762, 82199]),
    (SECOND_GIVER, "Người tặng nước lần hai", "Lấy nước từ chính ô suối nơi 083 nằm, một giờ sau tặng 1 đơn vị.", [99154, 99256]),
]  # fmt: skip
MINOR_ROLES = [("npc-051", "Lấy cạn suối đầu tiên; lời kể không nêu tên", [77134]), ("npc-063", "Lấy cạn suối thứ hai; lời kể không nêu tên", [77352])]
NOT_USED = [
    ("npc-057", "Có trong nhóm nhân vật VS1 vì một lần tranh thức ăn ở tick 313, trước câu chuyện này 148 giờ."),
    ("npc-075", "Có trong nhóm nhân vật VS1 vì trò chuyện ở tick 77 đến 83; không liên quan tới chuỗi sự kiện này."),
]

SCENES = [
    {
        "title": "Trên mặt nước",
        "sentences": [
            ("{hero} has collapsed on a spring.", "{hero} gục ngay trên một ô suối.", OBSERVED,
             [("resident", "hero", HERO), ("collapse", 82140, HERO), ("at", HERO, 502, LAST), ("at", HERO, 503, LAST)]),
            ("The spring holds {units} unit of water.", "Ô suối vẫn còn {units} đơn vị nước.", OBSERVED, [("units", "units", LAST, 82140)]),
            ("This is how it got there.", "Đây là con đường dẫn tới đó.", DRAMATIZED, []),
        ],
        "focus": 82140, "place": LAST,
        "visual": "Ô suối nhỏ giữa đồng cỏ, nhìn từ trên. 083 nằm yên trên ô suối. Một chấm nước duy nhất còn sáng. 060 cũng ở ô này; để mờ ở rìa khung hình, không giấu.",
        "camera": "Cận từ trên thẳng xuống, giữ yên 3 giây rồi kéo lên nhanh cho tới khi thấy cả hòn đảo.",
        "screen": ("COMPUTER SIMULATION · Day {day}, hour {hour}", "MÔ PHỎNG MÁY TÍNH · Ngày {day}, giờ {hour}", [("day", "day", 82140), ("hour_of_day", "hour", 82140)]),
    },
    {
        "title": "Một trong một trăm",
        "sentences": [
            ("{people} residents share this simulated island.", "{people} cư dân cùng sống trên hòn đảo mô phỏng này.", OBSERVED, [("population", "people")]),
            ("For {days} days, 083 keeps full health.", "Trong {days} ngày, 083 giữ nguyên máu tối đa.", OBSERVED, [("full_days_at", "days", HERO, "health", 100)]),
            ("On day {day}, its health is {health}, and it has no water.", "Sang ngày thứ {day}, máu còn {health}, và nó không mang theo chút nước nào.", OBSERVED,
             [("day", "day", START), ("value", "health", START, "before.npc-083.needs.health"), ("fact", START, "before.npc-083.inventory.water", 0)]),
        ],
        "focus": START, "place": None,
        "visual": "Toàn đảo với 100 chấm di chuyển. Một chấm được khoanh sáng. Thanh máu đầy, sau đó chuyển tới mức 34.",
        "camera": "Toàn cảnh, đẩy chậm vào 083 tại (54,16).",
        "screen": ("{hero} · Health {health} · Water {water}", "{hero} · Máu {health} · Nước {water}", [("resident", "hero", HERO), ("value", "health", START, "before.npc-083.needs.health"), ("value", "water", START, "before.npc-083.inventory.water")]),
    },
    {
        "title": "Suối thứ nhất",
        "sentences": [
            ("It heads for the nearest spring with water.", "Nó đi tới con suối gần nhất còn nước.", INFERRED, [("act", START, HERO, "MOVE", None, "water"), ("nearest", START)]),
            ("Someone else empties it first.", "Một cư dân khác lấy cạn trước.", OBSERVED, [("takes_last", 77134, "npc-051", FIRST), ("before", START, 77066, 77134)]),
        ],
        "focus": 77134, "place": FIRST,
        "visual": "Đường đi chấm sáng nối 083 với suối (52,13). Chấm npc-051 tới trước, số nước trên suối về 0, đường đi tắt.",
        "camera": "Bám theo 083 từ phía sau, dừng lại khi con suối phía trước tắt sáng.",
        "screen": ("Spring {n}: {left}", "Suối {n}: {left}", [("goal_number", "n", START, START), ("units", "left", FIRST, 77134)]),
    },
    {
        "title": "Hai, ba, bốn",
        "sentences": [
            ("It turns to a {n2} spring. Emptied.", "Nó chuyển sang suối thứ {n2}. Bị lấy cạn.", INFERRED,
             [("goal_number", "n2", START, 77167), ("redirected", 77066, 77134, 77167), ("takes_last", 77352, "npc-063", SECOND)]),
            ("A {n3}. Emptied.", "Suối thứ {n3}. Bị lấy cạn.", INFERRED, [("goal_number", "n3", START, 77377), ("redirected", 77167, 77352, 77377), ("takes_last", 77762, LAST_TAKER, THIRD)]),
            ("A {n4}. {giver} takes the last unit.", "Suối thứ {n4}. {giver} lấy đơn vị cuối cùng.", INFERRED,
             [("goal_number", "n4", START, 77786), ("redirected", 77377, 77762, 77786), ("resident", "giver", GIVER), ("takes_last", 78150, GIVER, FOURTH)]),
        ],
        "focus": 78150, "place": FOURTH,
        "visual": "Ba nhịp nhanh, cùng bố cục: đường đi sáng lên, một chấm khác chạm suối, đường đi tắt. Nhịp thứ ba dừng lâu hơn trên 030 để người xem nhớ.",
        "camera": "Ba cú cắt từ trên xuống; cú cuối đẩy cận vào 030 tại (54,21).",
        "screen": ("Spring {a}: {x} · Spring {b}: {y} · Spring {c}: {z}", "Suối {a}: {x} · Suối {b}: {y} · Suối {c}: {z}", [("goal_number", "a", START, 77167), ("units", "x", SECOND, 77352), ("goal_number", "b", START, 77377), ("units", "y", THIRD, 77762), ("goal_number", "c", START, 77786), ("units", "z", FOURTH, 78150)]),
    },
    {
        "title": "Suối thứ năm",
        "sentences": [
            ("It reaches a {n5}.", "Nó tới được suối thứ {n5}.", OBSERVED,
             [("goal_number", "n5", START, 78509), ("at", HERO, 477, FIFTH), ("act", 78509, HERO, "MOVE", None, "water")]),
            ("In that same hour, {rival} drains it.", "Ngay trong giờ đó, {rival} lấy cạn suối.", OBSERVED,
             [("resident", "rival", RIVAL), ("takes_last", 78523, RIVAL, FIFTH), ("same_hour", 78509, 78523)]),
        ],
        "focus": 78523, "place": FIFTH,
        "visual": "083 bước lên ô suối (54,22). 097 ở cùng ô, số nước chuyển từ 1 về 0.",
        "camera": "Ngang tầm nhân vật, đứng yên. Không cắt cảnh trong lúc số nước đổi.",
        "screen": ("Spring {n}: {a} → {b}", "Suối {n}: {a} → {b}", [("goal_number", "n", START, 78509), ("units", "a", FIFTH, 78509), ("units", "b", FIFTH, 78523)]),
    },
    {
        "title": "Về không",
        "sentences": [
            ("{hours} hours later, its health is {health}.", "{hours} giờ sau, máu của nó về {health}.", OBSERVED,
             [("hours", "hours", 78523, 78810), ("collapse", 78810, HERO), ("value", "health", 78810, "after.npc-083.needs.health")]),
            ("It can rest, eat and drink, but not walk or gather.", "Nó có thể nghỉ, ăn và uống, nhưng không thể đi hay thu thập.", INFERRED,
             [("cannot_walk_or_gather", HERO, 480, 487)]),
        ],
        "focus": 78810, "place": None,
        "visual": "083 dừng tại (54,23) và nằm xuống. Biểu tượng đi và thu thập mờ đi; nghỉ, ăn, uống vẫn sáng.",
        "camera": "Hạ dần từ trên xuống ngang mặt đất, rồi giữ yên.",
        "screen": ("COLLAPSED (can recover)", "GỤC (có thể hồi phục)", [("collapse", 78810, HERO), ("heals", 80574, HERO)]),
    },
    {
        "title": "Một đơn vị nước",
        "sentences": [
            ("{hours} hours on, {giver}, who emptied the {n4} spring, gives it {units} unit of water.",
             "Thêm {hours} giờ nữa, {giver}, người đã lấy cạn suối thứ {n4}, đưa cho nó {units} đơn vị nước.", OBSERVED,
             [("hours", "hours", 78810, 80312), ("resident", "giver", GIVER), ("goal_number", "n4", START, 77786), ("takes_last", 78150, GIVER, FOURTH), ("before", 78150, 80312),
              ("act", 80312, GIVER, "GIFT", HERO, "water"), ("received", "units", 80312, HERO), ("fact", 80312, "location", [53, 23]), ("at", HERO, 485, 1526)]),
        ],
        "focus": 80312, "place": None,
        "visual": "030 đứng ở ô kề bên (53,23). Một chấm nước chuyển từ 030 sang 083. Không có cử chỉ biểu cảm.",
        "camera": "Trung cảnh hai nhân vật, máy đứng yên; lia chậm theo chấm nước.",
        "screen": ("+{units} water", "+{units} nước", [("received", "units", 80312, HERO)]),
    },
    {
        "title": "Từ không lên bốn",
        "sentences": [
            ("It drinks, then rests.", "Nó uống, rồi nghỉ.", OBSERVED, [("act", 80472, HERO, "DRINK"), ("heals", 80574, HERO), ("before", 80312, 80472, 80574)]),
            ("Its health goes from {low} to {high}, and it walks again.", "Máu tăng từ {low} lên {high}, và nó đi lại được.", OBSERVED,
             [("value", "low", 80574, "before.npc-083.needs.health"), ("value", "high", 80574, "after.npc-083.needs.health"), ("act", 80677, HERO, "MOVE", None, "water")]),
        ],
        "focus": 80574, "place": None,
        "visual": "Thanh máu nhích từ 0 lên 4, chỉ một vạch mỏng. 083 đứng lên và bước đi về hướng suối.",
        "camera": "Cận thanh máu, sau đó máy bắt đầu di chuyển lại cùng 083.",
        "screen": ("Health {a} → {b}", "Máu {a} → {b}", [("value", "a", 80574, "before.npc-083.needs.health"), ("value", "b", 80574, "after.npc-083.needs.health")]),
    },
    {
        "title": "Lần nữa",
        "sentences": [
            ("At another spring it gathers {units} unit, collapses, drinks, and gets up again.", "Ở một suối khác, nó lấy được {units} đơn vị, gục xuống, uống, rồi lại đứng dậy.", OBSERVED,
             [("act", 81184, HERO, "GATHER", None, "water"), ("received", "units", 81184, HERO), ("collapse", 81203, HERO), ("act", 81294, HERO, "DRINK"), ("heals", 81395, HERO), ("before", 81184, 81203, 81294, 81395)]),
        ],
        "focus": 81203, "place": 1336,
        "visual": "Một nhịp duy nhất, không lặp lại chuỗi trước: 083 lấy 1 nước từ suối, gục rồi đứng dậy tại (56,20).",
        "camera": "Một cú máy liền, bám ngang theo 083.",
        "screen": ("Health {a} → {b} → {c}", "Máu {a} → {b} → {c}", [("value", "a", 81203, "before.npc-083.needs.health"), ("value", "b", 81203, "after.npc-083.needs.health"), ("value", "c", 81395, "after.npc-083.needs.health")]),
    },
    {
        "title": "Tới nơi",
        "sentences": [
            ("Then it reaches a spring with water.", "Rồi nó bước lên một ô suối vẫn còn nước.", OBSERVED,
             [("act", 82121, HERO, "MOVE", None, "water"), ("at", HERO, 502, LAST), ("stock", LAST, 82121, 1)]),
            ("{hours} hour later, before gathering any, its health is {health}.", "{hours} giờ sau, khi chưa kịp lấy chút nào, máu của nó về {health}.", OBSERVED,
             [("hours", "hours", 82121, 82140), ("collapse", 82140, HERO), ("value", "health", 82140, "after.npc-083.needs.health")]),
            ("{taker} takes the water.", "{taker} lấy phần nước đó.", OBSERVED, [("resident", "taker", LAST_TAKER), ("takes_last", 82199, LAST_TAKER, LAST), ("same_hour", 82140, 82199)]),
        ],
        "focus": 82140, "place": LAST,
        "visual": "Trở lại đúng khung hình của cảnh 1. 083 bước vào ô (53,16) và gục. 060, đã ở cùng ô từ giờ trước, lấy nước; chấm nước cuối cùng tắt.",
        "camera": "Lặp lại góc máy của cảnh 1: thẳng từ trên xuống, đứng yên.",
        "screen": ("Water underfoot: {a} → {b}", "Nước dưới chân: {a} → {b}", [("units", "a", LAST, 82140), ("units", "b", LAST, 82199)]),
    },
    {
        "title": "Món quà thứ hai",
        "sentences": [
            ("After {hours} hours down, {helper} gives it {units} unit of water.", "Sau {hours} giờ nằm gục, {helper} đưa cho nó {units} đơn vị nước.", OBSERVED,
             [("hours", "hours", 82140, 99256), ("steady", HERO, "health", 0, 503, 633), ("resident", "helper", SECOND_GIVER), ("act", 99256, SECOND_GIVER, "GIFT", HERO, "water"), ("received", "units", 99256, HERO)]),
            ("It drinks, but hunger is at {hunger}, and rest heals only when both needs are low.", "Nó uống, nhưng mức đói đang là {hunger}, và nghỉ ngơi chỉ hồi máu khi cả đói và khát đều thấp.", INFERRED,
             [("act", 99363, HERO, "DRINK"), ("value", "hunger", 99464, "before.npc-083.needs.hunger"), ("rest_blocked_by", 99464, HERO, "hunger")]),
        ],
        "focus": 99256, "place": LAST,
        "visual": "086 đứng cùng ô với 083, một chấm nước chuyển sang 083. Thanh khát hạ xuống, thanh đói vẫn đầy, thanh máu đứng yên ở 0.",
        "camera": "Cùng bố cục với cảnh 7 để người xem tự so sánh; đẩy vào thanh đói.",
        "screen": ("Day {day} · Thirst {t} · Hunger {h} · Health {p}", "Ngày {day} · Khát {t} · Đói {h} · Máu {p}", [("day", "day", 99363), ("value", "t", 99363, "after.npc-083.needs.thirst"), ("value", "h", 99363, "after.npc-083.needs.hunger"), ("value", "p", 99363, "after.npc-083.needs.health")]),
    },
    {
        "title": "Ngày ba mươi",
        "sentences": [
            ("On day {day}, the simulation ends.", "Ngày thứ {day}, mô phỏng kết thúc.", OBSERVED, [("day", "day", 109720), ("run_ends", 109720)]),
            ("083 is still on the spring, at {health} health.", "083 vẫn ở trên ô suối, máu bằng {health}.", OBSERVED,
             [("value", "health", 109720, "after.npc-083.needs.health"), ("steady", HERO, "health", 0, 503, 720), ("at", HERO, 503, LAST), ("at", HERO, 720, LAST)]),
            ("The island still holds {water} units of water.", "Hòn đảo vẫn còn {water} đơn vị nước.", OBSERVED, [("island", "water", "water", 109720)]),
            ("Within {steps} steps of 083, there are {near}.", "Trong vòng {steps} bước quanh 083, chỉ có {near}.", OBSERVED, [("near", "steps", "near", HERO, "water", 10, 109720)]),
        ],
        "focus": 109720, "place": LAST,
        "visual": "Vẫn khung hình đó, 083 nằm yên. Kéo lên toàn đảo: các ô suối còn nước lần lượt sáng; vòng 10 bước quanh 083 gần như tối.",
        "camera": "Kéo lên chậm và liên tục tới toàn cảnh, giữ 3 giây rồi tối dần.",
        "screen": ("End of run · Day {day} · {water} water left on the island", "Kết thúc run · Ngày {day} · Toàn đảo còn {water} nước", [("day", "day", 109720), ("island", "water", "water", 109720)]),
    },
]  # fmt: skip

TITLES = [
    ("It Collapsed on a Spring", "Nó gục ngay trên một ô suối", "Đề xuất chính. Đúng nguyên văn sự kiện, tạo câu hỏi ngay.", [82140]),
    ("Five Springs, No Water", "Năm con suối, không giọt nước", "Nhấn vào chuỗi suối ở nửa đầu: 083 không lấy được đơn vị nào từ cả năm.", [77134, 77352, 77762, 78150, 78523]),
    ("5,613 Units of Water. Twenty Within Reach.", "5.613 đơn vị nước. Hai mươi trong tầm với.", "Tương phản mạnh nhất, nhưng lộ câu kết. 'Within reach' là cách nói hình ảnh cho 10 bước, vì 083 không đi được, nên thuộc loại DRAMATIZED.", [109720]),
]

THUMBNAILS = [
    ("Nhìn thẳng từ trên: một hình người nằm trên ô suối tròn, đúng một chấm nước sáng bên dưới.", "1 UNIT LEFT", "Hình DRAMATIZED, chữ OBSERVED (seq 82140)", "Đề xuất chính; đi cùng tiêu đề 1."),
    ("Bản đồ tối với năm ô suối nối bằng một đường đi, cả năm đều ghi số 0.", "0 · 0 · 0 · 0 · 0", "Hình DRAMATIZED, chữ OBSERVED (seq 77134, 77352, 77762, 78150, 78523)", "Đi cùng tiêu đề 2."),
    ("Toàn đảo với nhiều điểm nước sáng ở xa, một vòng tròn tối quanh 083.", "5,613 vs 20", "Hình DRAMATIZED, chữ OBSERVED (cuối run)", "Đi cùng tiêu đề 3; lộ câu kết."),
]  # fmt: skip
