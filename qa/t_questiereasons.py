# Catch-up's reasons ("needs a profession") come from Questie's IsDoableVerbose. Questie 12 takes (questId, returnText,
# returnBrief, withRequirements) as of 12.21 and gives "" when returnText is false; older builds took (questId, debugPrint, returnText,
# returnBrief). Sterling must get the brief reason from both, and never show a blank one.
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
do('''
local Q = QUESTIE_Q
Q[40] = { name = "Ingredients for the Forge", zoneOrSort = 500, requiredLevel = 15, questLevel = 30, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[41] = { name = "Replaced Errand", zoneOrSort = 500, requiredLevel = 30, questLevel = 33, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[42] = { name = "Harvest Wishes", zoneOrSort = 500, requiredLevel = 10, questLevel = 20, startedBy = { { 11 } }, finishedBy = { { 11 } } }
BRIEF = { [40] = "Unavailable: Profession missing", [41] = "Unavailable: Exclusive quest completed", [42] = "Unavailable: Event inactive" }
local DB = QuestieLoader:ImportModule("QuestieDB")
local base = DB.IsDoable
DB.IsDoable = function(id) if BRIEF[id] then return false end return base(id) end
-- Questie 12: no text unless returnText, the brief one with returnBrief
DB.IsDoableVerbose = function(id, returnText, returnBrief)
  if not returnText then return "", false, 0 end
  if BRIEF[id] then return returnBrief and BRIEF[id] or ("Quest " .. id .. " is unavailable"), true, 29 end
  return returnBrief and "Available" or ("Quest " .. id .. " is available"), false, 0
end
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "DRUID" } }
S.snaps["Brannoc Ashvale"] = { log = {}, completed = { [1] = true, [40] = true, [41] = true, [42] = true }, rank = {}, seq = 3, at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
''')

# The list for the test zone: { qid = (state, why) }. seq changes so the cached list is built again.
def plan(seq):
    do('S.snaps["Brannoc Ashvale"].seq = %d; S.Refresh()' % seq)
    return {int(k): (str(v.state), str(v.why or "")) for k, v in do('''
local out = {}
for _, item in ipairs(S.CatchupPlan("Brannoc Ashvale", 500).ordered) do out[item.qid] = { state = item.state, why = item.why } end
return out''').items()}

p = plan(4)
check("Questie 12.21: a profession quest says 'needs a profession'", p.get(40) == ("other", "needs a profession"), p.get(40))
check("Questie 12.21: a replaced quest says 'another quest replaced it'", p.get(41) == ("other", "another quest replaced it"), p.get(41))
check("Questie 12.21: a holiday quest says so", p.get(42) == ("other", "holiday quest, not active now"), p.get(42))
check("a quest you can take is still ready", p.get(1, ("",))[0] == "ready", p.get(1))

# older Questie: (questId, debugPrint, returnText, returnBrief)
do('''
local DB = QuestieLoader:ImportModule("QuestieDB")
DB.IsDoableVerbose = function(id, debugPrint, returnText, returnBrief)
  if not returnText then return "", false, 0 end
  if BRIEF[id] then return returnBrief and BRIEF[id] or ("Quest " .. id .. " is unavailable"), true, 29 end
  return returnBrief and "Available" or ("Quest " .. id .. " is available"), false, 0
end
''')
p = plan(5)
check("older Questie: still 'needs a profession'", p.get(40) == ("other", "needs a profession"), p.get(40))

# a Questie that answers with nothing: a plain reason, never a blank one
do('QuestieLoader:ImportModule("QuestieDB").IsDoableVerbose = function() return "", false, 0 end')
p = plan(6)
check("no reason from Questie: 'not available to you', not blank", p.get(40) == ("other", "not available to you"), p.get(40))

# the Catch-up tab shows the reason
do('''
local DB = QuestieLoader:ImportModule("QuestieDB")
DB.IsDoableVerbose = function(id, returnText, returnBrief)
  if not returnText then return "", false, 0 end
  if BRIEF[id] then return returnBrief and BRIEF[id] or "unavailable", true, 29 end
  return "Available", false, 0
end
S.snaps["Brannoc Ashvale"].seq = 7
S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 500; S.UI_Update()''')
shown = [str(t) for t in do('local out = {}; local p = S.UI_Page("catchup"); for i = 1, 40 do local r = p.PlanRow(i); if r:IsShown() then out[#out + 1] = (r.text:GetText() or "") .. " | " .. (r.meta:GetText() or "") end end return out').values()]
check("the tab shows 'needs a profession' next to the quest", any("Ingredients for the Forge" in s and "needs a profession" in s for s in shown), shown)
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
