# Catch-up's zone list shows 5 zones; with more, a scroll bar like the quest list's appears beside it, and dragging it
# (or the wheel) scrolls the zones. With 5 or fewer there is no bar.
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
# one quest in each of 8 zones (areas 501..508)
do('''
local done = {}
for i = 1, 8 do
  QUESTIE_Q[80 + i] = { name = "Errand " .. i, zoneOrSort = 500 + i, requiredLevel = 30, questLevel = 34, startedBy = { { 10 } }, finishedBy = { { 10 } } }
  done[80 + i] = true
end
S.ReadCompleted = function() return { [6] = true } end
SterlingQuestDB.partners = { { name = "Brannoc Ashvale", on = true, k1 = "aa", k2 = "bb", class = "HUNTER" } }
S.snaps["Brannoc Ashvale"] = { log = {}, completed = done, rank = {}, seq = 3, at = time() - 100, level = 39, source = "live", name = "Brannoc Ashvale" }
S.UI_Toggle(true); S.UI_Tab("catchup"); S.UI_Update()
''')

# The zone names on screen, and whether the bar is up
def view():
    names = [str(v) for v in do('local out = {}; for _, r in ipairs(S.UI_Page("catchup").zoneRows) do if r:IsShown() then out[#out + 1] = r.text:GetText() end end return out').values()]
    return names, bool(do('return S.UI_Page("catchup").zsb:IsShown()'))

names, bar = view()
check("8 zones: 5 on screen", len(names) == 5, names)
check("8 zones: the scroll bar is up", bar)
check("the bar knows 5 of 8 show", do('local b = S.UI_Page("catchup").zsb; return b.visible == 5 and b.total == 8 and b.offset == 0'))
first = names[0]
do('local p = S.UI_Page("catchup"); p.zoneOffset = 0; S.UI_Update()')
do('local b = S.UI_Page("catchup").zsb; b.offset = 3; S.UI_Page("catchup").zoneOffset = 3; S.UI_Update()')
names, bar = view()
check("scrolled to the end: the last zones show", len(names) == 5 and first not in names, names)
check("...and the bar follows", do('return S.UI_Page("catchup").zsb.offset == 3'))
do('local p = S.UI_Page("catchup"); p.zoneBox._scripts.OnMouseWheel(p.zoneBox, 1)')
check("the wheel still scrolls back", do('return S.UI_Page("catchup").zoneOffset == 2 and S.UI_Page("catchup").zsb.offset == 2'))

# 3 zones: no bar
do('local done = {}; for i = 1, 3 do done[80 + i] = true end; S.snaps["Brannoc Ashvale"].completed = done; S.snaps["Brannoc Ashvale"].seq = 4; S.UI_Update()')
names, bar = view()
check("3 zones: all show, no bar", len(names) == 3 and not bar, (names, bar))
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
