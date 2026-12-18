# "Not available to you" names who a quest is for: "Warrior only", "Hunter or Druid only", "Night Elf only", "Alliance only",
# "Blacksmithing only", "needs Blacksmithing 150". Too many to name, or nothing to name them by, keeps the plain reason.
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
P = sim.Player("Kaelith Emberfall", [], [6], level=38, account=ACC, questie=True, tomtom=True)
L, S = P.L, P.S
def do(code): return L.eval("function(S) " + code + " end")(S)
# the stub player is a Troll hunter (class flag 4). Class flags: Warrior 1, Paladin 2, Hunter 4, Priest 16, Mage 128, Warlock 256, Druid 1024.
do('''
local Q = QUESTIE_Q
local function add(id, name, fields)
  Q[id] = { name = name, zoneOrSort = 500, requiredLevel = 30, questLevel = 32, startedBy = { { 10 } }, finishedBy = { { 10 } } }
  for k, v in pairs(fields) do Q[id][k] = v end
end
add(50, "Warrior Calling", { requiredClasses = 1 })
add(51, "Wild Bond", { requiredClasses = 1 + 1024 })
add(52, "Light and Arcana", { requiredClasses = 2 + 16 + 128 })
add(53, "Four Paths", { requiredClasses = 2 + 16 + 128 + 256 })
add(54, "Elven Rite", { requiredRaces = 8 })
add(55, "For the Alliance", { requiredRaces = 77 })
add(56, "Skyborne Oath", { requiredRaces = 4294967296 })
add(57, "Bamboo Path", { requiredRaces = 8388608 + 16777216 + 33554432 })
add(58, "Ingredients for the Forge", { requiredSkill = { 164, 1 } })
add(59, "Master's Anvil", { requiredSkill = { 164, 150 } })
add(60, "Mystery Craft", { requiredSkill = { 999, 1 } })
REASON = { [50] = "Unavailable: Class requirement", [51] = "Unavailable: Class requirement", [52] = "Unavailable: Class requirement",
  [53] = "Unavailable: Class requirement", [54] = "Unavailable: Race requirement", [55] = "Unavailable: Race requirement", [56] = "Unavailable: Race requirement",
  [57] = "Unavailable: Race requirement", [58] = "Unavailable: Profession missing", [59] = "Unavailable: Profession skill", [60] = "Unavailable: Profession missing" }
local DB = QuestieLoader:ImportModule("QuestieDB")
local base, baseVerbose = DB.IsDoable, DB.IsDoableVerbose
DB.IsDoable = function(id) if REASON[id] then return false end return base(id) end
DB.IsDoableVerbose = function(id, ...) if REASON[id] then return REASON[id], true, 1 end return baseVerbose(id, ...) end
DB.raceKeys = { ALL_ALLIANCE = 77, ALL_HORDE = 178 }
local real = QuestieLoader.ImportModule
QuestieLoader.ImportModule = function(self, n)
  if n == "QuestieProfessions" then return { GetProfessionName = function(_, id) return ({ [164] = "Blacksmithing" })[id] end } end
  return real(self, n)
end
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "WARRIOR" } }
local done = {}
for id = 50, 60 do done[id] = true end
S.snaps["Brannoc Ashvale"] = { log = {}, completed = done, rank = {}, seq = 3, at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
''')

# The list for the test zone: { qid = (state, why) }. seq changes so the cached list is built again.
def plan(seq):
    do('S.snaps["Brannoc Ashvale"].seq = %d; S.Refresh()' % seq)
    return {int(k): (str(v.state), str(v.why or "")) for k, v in do('''
local out = {}
for _, item in ipairs(S.CatchupPlan("Brannoc Ashvale", 500).ordered) do out[item.qid] = { state = item.state, why = item.why } end
return out''').items()}

p = plan(4)
check("one class: 'Warrior only'", p.get(50) == ("other", "Warrior only"), p.get(50))
check("two classes: 'Warrior or Druid only'", p.get(51) == ("other", "Warrior or Druid only"), p.get(51))
check("three classes: 'Paladin, Priest or Mage only'", p.get(52) == ("other", "Paladin, Priest or Mage only"), p.get(52))
check("four classes: too many to name, 'wrong class'", p.get(53) == ("other", "wrong class"), p.get(53))
check("one race: 'Night Elf only'", p.get(54) == ("other", "Night Elf only"), p.get(54))
check("Questie's Alliance mask: 'Alliance only'", p.get(55) == ("other", "Alliance only"), p.get(55))
check("Forever's Skyborne bit (past 32): 'High Order Skyborne only'", p.get(56) == ("other", "High Order Skyborne only"), p.get(56))
check("Pandaren in all three bits: named once", p.get(57) == ("other", "Pandaren only"), p.get(57))
check("a profession you don't have: 'Blacksmithing only'", p.get(58) == ("other", "Blacksmithing only"), p.get(58))
check("not enough skill: 'needs Blacksmithing 150'", p.get(59) == ("other", "needs Blacksmithing 150"), p.get(59))
check("a profession Questie can't name: 'needs a profession'", p.get(60) == ("other", "needs a profession"), p.get(60))

# without Questie's faction masks the races are listed
do('QuestieLoader:ImportModule("QuestieDB").raceKeys = nil')
p = plan(5)
check("no faction masks: Alliance races by name (more than three: 'wrong race')", p.get(55) == ("other", "wrong race"), p.get(55))

# the Catch-up tab shows the names
do('S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 500; p.offset = 999; S.UI_Update()')
shown = [str(t) for t in do('local out = {}; local p = S.UI_Page("catchup"); for _, r in ipairs(p.planRows) do if r:IsShown() then out[#out + 1] = (r.text:GetText() or "") .. " | " .. (r.meta:GetText() or "") end end return out').values()]
check("the tab shows 'Blacksmithing only' next to the quest", any("Ingredients for the Forge" in s and "Blacksmithing only" in s for s in shown), shown)
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
