# Catch-up must never route you to quests you can't take: another class's or race's quests, profession quests,
# or the rest of a chain that starts with one. They stay listed under "Not available to you" with the reason.
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
P = sim.Player("Kaelith Emberfall", [(14, "Hunter Trial"), (2, "Fishy Business")], [6], level=38, account=ACC, questie=True, tomtom=True)
L, S = P.L, P.S
def do(code): return L.eval("function(S) " + code + " end")(S)
# the stub player is a Troll hunter (HUNTER: class id 3, flag 4). Warrior is flag 1.
do('''
local Q = QUESTIE_Q
Q[10] = { name = "Warrior Calling", zoneOrSort = 500, requiredLevel = 30, requiredClasses = 1, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[11] = { name = "Warrior Trial", zoneOrSort = 500, requiredLevel = 30, requiredClasses = 1, preQuestSingle = { 10 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[12] = { name = "Warrior Reward", zoneOrSort = 500, requiredLevel = 30, preQuestSingle = { 11 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[13] = { name = "After Class Only", zoneOrSort = 500, requiredLevel = 30, preQuestSingle = { 7 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[14] = { name = "Hunter Trial", zoneOrSort = 500, requiredLevel = 30, requiredClasses = 4 + 1024, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[15] = { name = "Hunter Calling", zoneOrSort = 500, requiredLevel = 30, requiredClasses = 4, preQuestSingle = { 1 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[16] = { name = "Either Way", zoneOrSort = 500, requiredLevel = 30, preQuestSingle = { 10, 1 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[17] = { name = "Herbal Remedy", zoneOrSort = 500, requiredLevel = 30, preQuestSingle = { 1 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[18] = { name = "Elven Rite", zoneOrSort = 500, requiredLevel = 30, requiredRaces = 8, startedBy = { { 11 } }, finishedBy = { { 11 } } }
-- Questie's own verdicts: the chain parts report the missing pre-quest, not the class (the order varies between Questie builds)
local DB = QuestieLoader:ImportModule("QuestieDB")
local base, baseVerbose = DB.IsDoable, DB.IsDoableVerbose
local REASON = { [10] = "Unavailable: Class requirement", [11] = "Unavailable: Incomplete pre-quest", [12] = "Unavailable: Incomplete pre-quest",
  [13] = "Unavailable: Incomplete pre-quest", [15] = "Unavailable: Incomplete pre-quest", [16] = "Unavailable: Incomplete pre-quest",
  [17] = "Unavailable: Profession missing", [18] = "Unavailable: Race requirement" }
DB.IsDoable = function(id) if REASON[id] then return false end return base(id) end
DB.IsDoableVerbose = function(id, ...) if REASON[id] then return REASON[id], true, 1 end return baseVerbose(id, ...) end
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "WARRIOR" } }
S.snaps["Brannoc Ashvale"] = { log = {}, completed = { [1] = true, [3] = true, [7] = true, [10] = true, [11] = true, [12] = true, [13] = true, [15] = true,
  [16] = true, [17] = true, [18] = true }, rank = {}, seq = 3, at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
''')

def plan():
    do('S.Refresh()')
    return {int(k): (str(v.state), str(v.why or "")) for k, v in do('''
local out = {}
local plan = S.CatchupPlan("Brannoc Ashvale", 500)
for _, item in ipairs(plan.ordered) do out[item.qid] = { state = item.state, why = item.why } end
return out''').items()}
p = plan()
check("a quest for another class: not available, 'Warrior only'", p.get(10) == ("other", "Warrior only"), p.get(10))
check("its follow-up (class flag, Questie blames the pre-quest): 'Warrior only'", p.get(11) == ("other", "Warrior only"), p.get(11))
check("a chain part with no class flag after it: 'Warrior only'", p.get(12) == ("other", "Warrior only"), p.get(12))
check("a quest after the stub's class-only quest 7: not available", p.get(13) == ("other", "wrong class"), p.get(13))
check("your own class's quest after a normal quest stays locked", p.get(15, ("",))[0] == "locked", p.get(15))
check("any-of prerequisites: one you can take keeps it locked", p.get(16, ("",))[0] == "locked", p.get(16))
check("a profession quest behind a prerequisite: 'needs a profession'", p.get(17) == ("other", "needs a profession"), p.get(17))
check("a normal locked quest (3) stays locked", p.get(3, ("",))[0] == "locked", p.get(3))
check("Questie names the race (no QuestiePlayer): 'Night Elf only'", p.get(18) == ("other", "Night Elf only"), p.get(18))

# the path: never a step for a quest you can't take
do('S.CatchupStart("Brannoc Ashvale", 500, true)')
steps = do('local out = {}; for _, leg in ipairs(S.legs or {}) do for _, step in ipairs(leg.steps) do if step.qid then out[#out + 1] = step.qid end end end return out')
qids = set(int(v) for v in steps.values())
check("path has steps", len(qids) > 0, qids)
check("no step for another class's quests or their chain", not (qids & {10, 11, 12, 13}), sorted(qids))
check("no step for profession or race quests", not (qids & {17, 18}), sorted(qids))
check("locked quests of your own still in the path", {3, 15, 16} <= qids, sorted(qids))

# Questie's QuestiePlayer knows the race (WoW Forever has its own races), and is asked first
do('''
local real = QuestieLoader.ImportModule
QuestieLoader.ImportModule = function(self, n)
  if n == "QuestiePlayer" then return { HasRequiredRace = function(flags) return flags ~= 8 end } end
  return real(self, n)
end
local DB = QuestieLoader:ImportModule("QuestieDB")
local before = DB.IsDoableVerbose
DB.IsDoableVerbose = function(id, ...) if id == 18 then return "Unavailable: Incomplete pre-quest", true, 1 end return before(id, ...) end
QUESTIE_Q[18].preQuestSingle = { 1 }
QUESTIE_Q[19] = { name = "Troll Rite", zoneOrSort = 500, requiredLevel = 30, requiredRaces = 128, preQuestSingle = { 1 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
local doable = DB.IsDoable
DB.IsDoable = function(id) if id == 19 then return false end return doable(id) end
S.snaps["Brannoc Ashvale"].completed[19] = true
S.snaps["Brannoc Ashvale"].seq = 4
''')
p = plan()
check("race from QuestiePlayer, even when Questie blames the pre-quest", p.get(18) == ("other", "Night Elf only"), p.get(18))
check("a race you are stays locked", p.get(19, ("",))[0] == "locked", p.get(19))

# group sharing hints: don't offer a partner another class's quest
do('S.CanShare = function() return true end')
mine = {int(v.qid): (bool(v.ok), str(v.why or "")) for v in do('return S.ShareCandidates("Brannoc Ashvale").mine').values()}
check("share hint: your hunter quest isn't offered to a warrior", mine.get(14) == (False, "Hunter or Druid only"), mine)
check("share hint: a normal quest still is", mine.get(2, (False,))[0] is True, mine)
do('SterlingQuestDB.partners[1].class = "DRUID"')
mine = {int(v.qid): (bool(v.ok), str(v.why or "")) for v in do('return S.ShareCandidates("Brannoc Ashvale").mine').values()}
check("share hint: a druid can take a hunter-or-druid quest", mine.get(14, (False,))[0] is True, mine)
do('SterlingQuestDB.partners[1].class = nil')
mine = {int(v.qid): (bool(v.ok), str(v.why or "")) for v in do('return S.ShareCandidates("Brannoc Ashvale").mine').values()}
check("share hint: class unknown (older Sterling) is not held against them", mine.get(14, (False,))[0] is True, mine)

# the Catch-up tab shows the reason in the list
do('S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 500; S.UI_Update()')
shown = [str(t) for t in do('local out = {}; local p = S.UI_Page("catchup"); for i = 1, 40 do local r = p.PlanRow(i); if r:IsShown() then out[#out + 1] = (r.text:GetText() or "") .. " | " .. (r.meta:GetText() or "") end end return out').values()]
check("the tab lists 'Not available to you'", any("Not available to you" in s for s in shown), shown)
check("Warrior Calling shows 'Warrior only'", any("Warrior Calling" in s and "Warrior only" in s for s in shown), shown)
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
