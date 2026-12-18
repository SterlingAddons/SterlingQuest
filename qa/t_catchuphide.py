# Catch-up's two list options in Options > Sync, both off by default. "Hide unavailable quests" (also a small "hide" on the
# "Not available to you" heading) leaves out that whole group: another class or race, a profession, replaced and the rest.
# "Hide low-level (grey) quests" leaves out quests the game shows grey, from its own trivial range, except where a listed
# quest that isn't grey needs them first (the start of a long chain). Zone counts always match the list.
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
P = sim.Player("Kaelith Emberfall", [(2, "Fishy Business"), (21, "Old Favour")], [6], level=38, account=ACC, questie=True, tomtom=True)
L, S = P.L, P.S
def do(code): return L.eval("function(S) " + code + " end")(S)
# the stub player is a level 38 Troll hunter (HUNTER: class flag 4). Warrior is flag 1. Grey: more than 8 levels under you.
do('''
local Q = QUESTIE_Q
Q[10] = { name = "Warrior Calling", zoneOrSort = 500, requiredLevel = 30, questLevel = 32, requiredClasses = 1, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[11] = { name = "Warrior Trial", zoneOrSort = 500, requiredLevel = 30, questLevel = 32, preQuestSingle = { 10 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[17] = { name = "Herbal Remedy", zoneOrSort = 500, requiredLevel = 30, questLevel = 34, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[20] = { name = "Old Errand", zoneOrSort = 500, requiredLevel = 20, questLevel = 25, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[21] = { name = "Old Favour", zoneOrSort = 500, requiredLevel = 20, questLevel = 25, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[22] = { name = "Faded Notice", zoneOrSort = 700, requiredLevel = 15, questLevel = 20, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[23] = { name = "Warrior Banner", zoneOrSort = 800, requiredLevel = 45, questLevel = 46, requiredClasses = 1, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[24] = { name = "Replaced Errand", zoneOrSort = 500, requiredLevel = 30, questLevel = 33, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[25] = { name = "Edge of Grey", zoneOrSort = 500, requiredLevel = 28, questLevel = 30, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[26] = { name = "Scaling Task", zoneOrSort = 500, requiredLevel = 10, questLevel = -1, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[27] = { name = "Odd One", zoneOrSort = 500, requiredLevel = 30, questLevel = 34, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[28] = { name = "Later On", zoneOrSort = 500, requiredLevel = 41, questLevel = 42, startedBy = { { 11 } }, finishedBy = { { 11 } } }
-- chains: grey at the start but worth doing at the end; grey all the way; and one that starts in another zone (like The Missing Diplomat)
Q[30] = { name = "Grey Start", zoneOrSort = 500, requiredLevel = 20, questLevel = 25, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[31] = { name = "Grey Middle", zoneOrSort = 500, requiredLevel = 22, questLevel = 27, preQuestSingle = { 30 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[32] = { name = "Worth Doing", zoneOrSort = 500, requiredLevel = 34, questLevel = 36, preQuestSingle = { 31 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[33] = { name = "Diplomat Start", zoneOrSort = 900, requiredLevel = 18, questLevel = 22, startedBy = { { 12 } }, finishedBy = { { 12 } } }
Q[34] = { name = "Diplomat Finish", zoneOrSort = 500, requiredLevel = 35, questLevel = 37, preQuestGroup = { 33 }, startedBy = { { 11 } }, finishedBy = { { 11 } } }
Q[36] = { name = "Grey Errand", zoneOrSort = 500, requiredLevel = 20, questLevel = 24, startedBy = { { 10 } }, finishedBy = { { 10 } } }
Q[37] = { name = "Grey Errand Again", zoneOrSort = 500, requiredLevel = 21, questLevel = 26, preQuestSingle = { 36 }, startedBy = { { 10 } }, finishedBy = { { 10 } } }
local DB = QuestieLoader:ImportModule("QuestieDB")
local base, baseVerbose = DB.IsDoable, DB.IsDoableVerbose
local REASON = { [10] = "Unavailable: Class requirement", [11] = "Unavailable: Incomplete pre-quest", [17] = "Unavailable: Profession missing",
  [23] = "Unavailable: Class requirement", [24] = "Unavailable: Exclusive quest completed", [31] = "Unavailable: Incomplete pre-quest",
  [32] = "Unavailable: Incomplete pre-quest", [34] = "Unavailable: Incomplete pre-quest group", [37] = "Unavailable: Incomplete pre-quest",
  [27] = "Unavailable: Odd requirement" }
DB.IsDoable = function(id) if REASON[id] then return false end return base(id) end
DB.IsDoableVerbose = function(id, ...) if REASON[id] then return REASON[id], true, 1 end return baseVerbose(id, ...) end
UnitQuestTrivialLevelRange = function(unit) return unit == "player" and 8 or nil end
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "WARRIOR" } }
S.snaps["Brannoc Ashvale"] = { log = {}, completed = { [1] = true, [10] = true, [11] = true, [17] = true, [20] = true, [21] = true, [22] = true, [23] = true,
  [24] = true, [25] = true, [26] = true, [30] = true, [31] = true, [32] = true, [33] = true, [34] = true, [36] = true, [37] = true, [27] = true,
  [28] = true }, rank = {}, seq = 3,
  at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
''')

# Zone counts: { zone = count }
def zones():
    do('S.Refresh()')
    return {int(k): int(v) for k, v in do('local out = {}; for _, zone in ipairs(S.CatchupZones("Brannoc Ashvale")) do out[zone.key] = zone.count end return out').items()}

# One zone's list: { qid = (state, why) }, and its "to go" total
def plan(zone=500):
    res = do('''
local plan = S.CatchupPlan("Brannoc Ashvale", %d)
if not plan then return nil end
local out = {}
for _, item in ipairs(plan.ordered) do out[item.qid] = { state = item.state, why = item.why } end
return { items = out, total = plan.total }''' % zone)
    if res is None: return None, 0
    return {int(k): (str(v.state), str(v.why or "")) for k, v in res["items"].items()}, int(res["total"])

# Every zone's count matches the number of quests its list holds
def counts_match():
    zs = zones()
    bad = {z: (n, plan(z)[1]) for z, n in zs.items() if n != plan(z)[1] or n != len(plan(z)[0])}
    return not bad, bad

# The quest ids in the path after Start path for a zone
def path(zone=500):
    do('S.CatchupStart("Brannoc Ashvale", %d, true)' % zone)
    return set(int(v) for v in do('local out = {}; for _, leg in ipairs(S.legs or {}) do for _, step in ipairs(leg.steps) do if step.qid then out[#out + 1] = step.qid end end end return out').values())

# Sets an option the way its checkbox does, by clicking the checkbox on the Options page
def click(label):
    return do('''
S.UI_Options()
for _, f in ipairs(FRAMES) do
  if f._kind == "CheckButton" and f.text and f.text:GetText() == "%s" then f:SetChecked(not f:GetChecked()); f._scripts.OnClick(f, "LeftButton"); return true end
end
return false''' % label)

# The Catch-up tab's rows on screen, as "text | details", scrolled to the bottom (where "Not available to you" is)
def shown():
    return [str(t) for t in do('''local p = S.UI_Page("catchup"); p.offset = 999; S.UI_Update()
local out = {}; for _, r in ipairs(p.planRows) do if r:IsShown() then out[#out + 1] = (r.text:GetText() or "") .. " | " .. (r.meta:GetText() or "") end end return out''').values()]

# --- defaults: everything listed, unavailable quests under "Not available to you"
items, total = plan()
zs = zones()
# the class reason's wording belongs to t_classquests.py; here only the group and that there is a reason
check("default: another class's quest under Not available to you, with a reason", items.get(10, ("",))[0] == "other" and items[10][1] != "", items.get(10))
check("default: the quest behind it too, with the same reason", items.get(11, ("",))[0] == "other" and items[11][1] == items.get(10, ("", ""))[1], items.get(11))
check("default: 'another quest replaced it'", items.get(24) == ("other", "another quest replaced it"), items.get(24))
check("default: a profession quest says 'needs a profession'", items.get(17) == ("other", "needs a profession"), items.get(17))
check("default: a reason without plain words keeps Questie's", items.get(27) == ("other", "Odd requirement"), items.get(27))
check("default: the zone with only a warrior quest is listed", zs.get(800) == 1, zs)
items800, _ = plan(800)
check("default: a warrior quest above your level is unavailable, not 'level too high'", items800 and items800.get(23, ("",))[0] == "other", items800)
check("default: grey quests show", 20 in items and 700 in zs, (sorted(items), zs))
good, bad = counts_match()
check("default: every zone's count matches its list", good, bad)
qids = path()
check("default: no path step for unavailable quests", qids and not (qids & {10, 11, 17, 24, 27}), sorted(qids))
check("default: the options are off", do('return S.Opt("catchupHideGrey", false) == false and S.Opt("catchupHideUnavailable", false) == false'))

# --- the small "hide" on the "Not available to you" heading
do('S.UI_Options(); S.UI_Page("options").ShowTab("sync"); SterlingQuestOptions:Hide(); S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 500; p.offset = 999; S.UI_Update()')
heads = [str(v) for v in do('''local out = {}; local p = S.UI_Page("catchup")
for _, r in ipairs(p.planRows) do if r:IsShown() and r.hide:IsShown() then out[#out + 1] = (r.text:GetText() or "") .. " | " .. (r.hide.label:GetText() or "") end end
return out''').values()]
check("only the Not available to you heading has a 'hide'", len(heads) == 1 and "Not available to you" in heads[0] and heads[0].endswith("| (hide)"), heads)
check("...on the heading's own row, not a row of its own", not any(t.strip(" |") in ("hide", "Hide unavailable quests") for t in shown()), shown())
P.chat()
clicked = do('local p = S.UI_Page("catchup"); for _, r in ipairs(p.planRows) do if r:IsShown() and r.hide:IsShown() then r.hide._scripts.OnClick(r.hide, "LeftButton"); return true end end return false')
check("clicking it turns the option on", clicked and do('return S.Opt("catchupHideUnavailable", false) == true'))
chat = P.chat()
check("...and chat says where to turn it back on", any("Options > Sync" in c for c in chat), chat)
items, total = plan()
zs = zones()
check("hidden: no Not available to you group left", not any(v[0] == "other" for v in items.values()), items)
check("hidden: other class, profession, replaced and odd quests are gone", not ({10, 11, 17, 24, 27} & set(items)), sorted(items))
check("hidden: a quest you can take later (level) stays", items.get(28, ("",))[0] == "level", items.get(28))
check("hidden: the zone with only a warrior quest is gone", 800 not in zs, zs)
good, bad = counts_match()
check("hidden: every zone's count matches its list", good, bad)
check("hidden: the tab shows no Not available to you heading, so no 'hide'", not any("Not available to you" in t for t in shown()), shown())
check("Options shows the option on (read again when shown)", do('''
S.UI_Options(); S.UI_Page("options").ShowTab("sync")
for _, f in ipairs(FRAMES) do
  if f._kind == "CheckButton" and f.text and f.text:GetText() == "Catch-up: hide unavailable quests" then return f:GetChecked() and true or false end
end
return false'''))
check("unticking it in Options brings them back", click("Catch-up: hide unavailable quests") and 10 in plan()[0] and 800 in zones() and do('return S.Opt("catchupHideUnavailable", false) == false'))

# --- hide grey quests
check("Options has 'Catch-up: hide low-level (grey) quests'", click("Catch-up: hide low-level (grey) quests"))
items, total = plan()
zs = zones()
check("grey hidden: a quest 13 levels under you is left out", 20 not in items, items.get(20))
check("grey hidden: the same quest in your log still shows", 21 in items, items.get(21))
check("grey hidden: 8 levels under you is not grey yet", 25 in items, items.get(25))
check("grey hidden: a quest that scales with you is not grey", 26 in items, items.get(26))
check("grey hidden: a zone with only grey quests is gone", 700 not in zs, zs)
good, bad = counts_match()
check("grey hidden: every zone's count matches its list", good, bad)
check("grey hidden: no grey quest in the path", 20 not in path(), sorted(path()))
check("grey chain to a quest worth doing: its grey start and middle stay", {30, 31, 32} <= set(items), sorted(items))
qids = path()
check("...and the path starts the chain from the beginning", {30, 31, 32} <= qids, sorted(qids))
check("a chain that is grey all the way is left out", not ({36, 37} & set(items)), sorted(items))
check("a chain's grey start in another zone keeps that zone listed", zs.get(900) == 1 and 33 in plan(900)[0], (zs, plan(900)[0]))
check("...and its end is listed here", items.get(34, ("",))[0] == "locked", items.get(34))
do('MYLEVEL = 39')
check("a level up re-checks grey (9 under you now)", 25 not in plan()[0], plan()[0].get(25))
do('MYLEVEL = 38; UnitQuestTrivialLevelRange = nil; GetQuestGreenRange = function() return 8 end; S.snaps["Brannoc Ashvale"].seq = 4')
check("older clients: GetQuestGreenRange gives the range", 20 not in plan()[0] and 25 in plan()[0], sorted(plan()[0]))
do('GetQuestGreenRange = function() error("not ready") end; S.snaps["Brannoc Ashvale"].seq = 5')
check("the game can't say: nothing is treated as grey", 20 in plan()[0] and 700 in zones(), sorted(plan()[0]))
do('GetQuestGreenRange = nil; UnitQuestTrivialLevelRange = function() return 8 end; S.snaps["Brannoc Ashvale"].seq = 6')
click("Catch-up: hide low-level (grey) quests")
check("clicked off again: grey quests are back", 20 in plan()[0] and 700 in zones())

# --- the Catch-up tab: a zone that disappears while it's open
do('S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 700; S.UI_Update()')
click("Catch-up: hide low-level (grey) quests")
do('S.UI_Tab("catchup"); S.UI_Update()')
click("Catch-up: hide low-level (grey) quests")
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
