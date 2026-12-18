# Catch-up's Lvl column shows the quest's own level in the game's difficulty colour, like the quest log: red, orange,
# yellow, green, grey. The game's GetQuestDifficultyColor when there is one, else the same steps with its grey range.
# A quest that scales with you shows the level it needs, plain.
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
# you're level 38; grey is more than 8 levels under you
do('''
local Q = QUESTIE_Q
local function add(id, name, need, level) Q[id] = { name = name, zoneOrSort = 500, requiredLevel = need, questLevel = level, startedBy = { { 10 } }, finishedBy = { { 10 } } } end
add(70, "Red Peril", 36, 43)
add(71, "Orange Trouble", 36, 41)
add(72, "Even Match", 34, 36)
add(73, "Green Errand", 28, 33)
add(74, "Grey Chore", 20, 25)
add(75, "Scaling Task", 20, -1)
add(76, "Far Ahead", 41, 46)
UnitQuestTrivialLevelRange = function() return 8 end
GetQuestDifficultyColor = nil
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "HUNTER" } }
local done = {}
for id = 70, 76 do done[id] = true end
S.snaps["Brannoc Ashvale"] = { log = {}, completed = done, rank = {}, seq = 3, at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
S.UI_Toggle(true); S.UI_Tab("catchup"); local p = S.UI_Page("catchup"); p.zone = 500
''')

# The Lvl column's text for each quest on the tab: { qid = text }, from the top and the bottom of the list
def lvls():
    out = {}
    for offset in (0, 999):
        rows = do('''local p = S.UI_Page("catchup"); p.offset = %d; S.UI_Update()
local out = {}; for _, r in ipairs(p.planRows) do if r:IsShown() and r.it and not r.chainRow then out[r.it.qid] = r.lvl:GetText() or "" end end return out''' % offset)
        out.update({int(k): str(v) for k, v in rows.items()})
    return out

v = lvls()
check("5 levels above you: red", v.get(70) == "|cffff1a1a43|r", v.get(70))
check("3 above: orange", v.get(71) == "|cffff804041|r", v.get(71))
check("2 under: yellow", v.get(72) == "|cffffd10036|r", v.get(72))
check("5 under: green", v.get(73) == "|cff40bf4033|r", v.get(73))
check("more than 8 under: grey", v.get(74) == "|cff80808025|r", v.get(74))
check("a quest that scales with you: the level it needs, plain", v.get(75) == "20", v.get(75))
check("level too high: the quest's own level (46), not the 41 it needs", v.get(76) == "|cffff1a1a46|r", v.get(76))

do('S.ColorBlind = function() return true end')
v = lvls()
check("colour-blind: level too high keeps its '!'", v.get(76) == "|cffff1a1a46!|r", v.get(76))
do('S.ColorBlind = function() return false end')

# the game's own colours win when the client has them
do('GetQuestDifficultyColor = function(level) return { r = 0, g = 0, b = 1 } end; S.snaps["Brannoc Ashvale"].seq = 4')
v = lvls()
check("GetQuestDifficultyColor is used when the client has it", v.get(73) == "|cff0000ff33|r", v.get(73))
do('GetQuestDifficultyColor = function() error("not now") end; S.snaps["Brannoc Ashvale"].seq = 5')
v = lvls()
check("...and if it errors, the same steps as the game", v.get(73) == "|cff40bf4033|r", v.get(73))
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
