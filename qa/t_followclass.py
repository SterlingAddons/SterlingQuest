# Following a recorded session must not route you to quests you can never take: a warrior partner's session
# gives a hunter no steps for warrior quests (or the chain behind them), profession or race quests.
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
P = sim.Player("Kaelith Emberfall", [(2, "Fishy Business")], [6], level=38, account=ACC, questie=True, tomtom=True)
L, S = P.L, P.S
def do(code): return L.eval("function(S) " + code + " end")(S)
# the stub player is a Troll hunter (HUNTER: class flag 4). Warrior is flag 1.
do('''
local Q = QUESTIE_Q
Q[10] = { name = "Warrior Calling", zoneOrSort = 500, requiredLevel = 30, requiredClasses = 1, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[11] = { name = "Warrior Trial", zoneOrSort = 500, requiredLevel = 30, preQuestSingle = { 10 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[17] = { name = "Herbal Remedy", zoneOrSort = 500, requiredLevel = 30, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[18] = { name = "Elven Rite", zoneOrSort = 500, requiredLevel = 30, requiredRaces = 8, startedBy = { { 11 } }, finishedBy = { { 11 } } }
local DB = QuestieLoader:ImportModule("QuestieDB")
local base, baseVerbose = DB.IsDoable, DB.IsDoableVerbose
local REASON = { [10] = "Unavailable: Class requirement", [11] = "Unavailable: Incomplete pre-quest", [17] = "Unavailable: Profession missing", [18] = "Unavailable: Race requirement" }
DB.IsDoable = function(id) if REASON[id] then return false end return base(id) end
DB.IsDoableVerbose = function(id, ...) if REASON[id] then return REASON[id], true, 1 end return baseVerbose(id, ...) end
S.ReadCompleted = function() return { [6] = true } end
S.Refresh()
local t0 = time() - 3600
local events = {}
-- One event of the warrior's session, at Warden Tal's spot
local function add(k, q, name) events[#events + 1] = { t = t0 + #events * 30, k = k, q = q, quest = name, npc = "Warden Tal", map = 1500, x = 40.5, y = 60.2 } end
for _, q in ipairs({ { 1, "Riverglade Cleanup" }, { 10, "Warrior Calling" }, { 11, "Warrior Trial" }, { 17, "Herbal Remedy" }, { 18, "Elven Rite" }, { 9, "Marsh Lights" }, { 6, "Already Mine" } }) do
  add("A", q[1], q[2]); add("O", q[1], q[2]); add("T", q[1], q[2])
end
add("T", 2, "Fishy Business")
WARRIOR_SESSION = { id = "warrior", name = "Bran's evening", char = "Brannoc Ashvale", realm = "R", start = t0, stop = t0 + #events * 30, events = events, trail = {}, zones = { Riverglades = true } }
''')

# The quest steps of your path after following the warrior's session: { qid = { kind = true } }
def steps():
    do('S.FollowSession(WARRIOR_SESSION, false)')
    out = {}
    for v in do('local out = {}; for _, leg in ipairs(S.legs or {}) do for _, step in ipairs(leg.steps) do if step.qid then out[#out + 1] = step.qid .. ":" .. step.kind end end end return out').values():
        qid, kind = str(v).split(":")
        out.setdefault(int(qid), set()).add(kind)
    return out

s = steps()
check("quests you can take keep their steps", s.get(1) == {"pickup", "objective", "turnin"} and s.get(9) == {"pickup", "objective", "turnin"}, s)
check("no step for another class's quest", 10 not in s, s.get(10))
check("no step for the quest behind it (no class flag of its own)", 11 not in s, s.get(11))
check("no step for a profession quest", 17 not in s, s.get(17))
check("no step for another race's quest", 18 not in s, s.get(18))
check("a quest you've done is still skipped", 6 not in s, s.get(6))
check("the turn-in for a quest in your log stays", s.get(2) == {"turnin"}, s.get(2))

# without Questie Sterling can't tell, so nothing is left out
do('''
REAL_LOADER = QuestieLoader
QuestieLoader = nil
''')
s = steps()
check("without Questie the warrior's quests stay (can't tell)", 10 in s and 11 in s, sorted(s))
do('QuestieLoader = REAL_LOADER')
s = steps()
check("Questie back: left out again", 10 not in s and 1 in s, sorted(s))
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
