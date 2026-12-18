# Options > Window size: dragging the slider must not rescale anything until you let go (rescaling the Options
# window moved the slider under the cursor, so the size ran away), a 100% button puts it back, and a size
# change keeps each window's top-left corner where it was on screen.
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
P = sim.Player("Kaelith Emberfall", account=ACC)
L, S = P.L, P.S
def do(code): return L.eval("function(S) " + code + " end")(S)
do('''
MOUSEDOWN = false
IsMouseButtonDown = function(b) return b == "LeftButton" and MOUSEDOWN end
S.UI_Toggle(true); S.UI_Options()
for _, f in ipairs(FRAMES) do if rawget(f, "ShowTab") and rawget(f, "sections") and f:IsVisible() then f.ShowTab("general") end end
SL = SterlingQuestScaleSlider; MAIN = SterlingQuestFrame; OPT = SterlingQuestOptions
-- the 100% button: the Button next to the slider
for _, c in ipairs({ SL:GetParent():GetChildren() }) do
  local p, rel = c:GetPoint()
  if rel == SL and c.GetText and c:GetText() == "100%" then NORMAL = c end
end
''')
def scale(): return float(do('return MAIN:GetScale()'))
def optscale(): return float(do('return OPT:GetScale()'))
def saved(): return float(do('return SterlingQuestDB.opts.scale or 1'))
def label(): return str(do('for _, r in ipairs({ SL:GetParent():GetChildren() }) do if r.GetText and (r:GetText() or ""):find("^Window size") then return r:GetText() end end return ""'))
def tick(): do('ADVANCE(0.05)')
def corner(): return [round(float(v), 3) for v in do('local e = MAIN:GetEffectiveScale(); return { MAIN:GetLeft() * e, MAIN:GetTop() * e }').values()]

check("slider and 100% button found", do('return SL ~= nil and NORMAL ~= nil') is True)
check("starts at 100%", scale() == 1 and "100%" in label(), (scale(), label()))
check("100% button greyed while at 100%", do('return NORMAL:IsEnabled()') is False)

before = corner()
do('MOUSEDOWN = true; SL:SetValue(1.25)'); tick(); tick()
check("dragging: the label follows", "125%" in label(), label())
check("dragging: no window is rescaled", scale() == 1 and optscale() == 1, (scale(), optscale()))
check("dragging: the setting isn't changed yet", saved() == 1, saved())
do('SL:SetValue(1.3)'); tick()
check("still dragging: still nothing rescaled", scale() == 1, scale())
do('MOUSEDOWN = false'); tick()
check("let go: every window takes the new size", scale() == 1.3 and optscale() == 1.3, (scale(), optscale()))
check("let go: the setting is saved", saved() == 1.3, saved())
after = corner()
check("the main window's top-left corner stays put on screen", all(abs(a - b) < 0.01 for a, b in zip(before, after)), (before, after))
check("100% button usable away from 100%", do('return NORMAL:IsEnabled()') is True)

do('SL:SetValue(1.1)'); tick()
check("mouse wheel or keys (no button down): applied on the next frame", scale() == 1.1 and saved() == 1.1, (scale(), saved()))

do('SL:SetValue(1.5)'); do('MOUSEDOWN = true; SL:GetParent():Hide(); MOUSEDOWN = false; SL:GetParent():Show()')
check("closing the page mid-change still applies it", saved() == 1.5, saved())

# saved spots of closed windows are converted, so they open where you left them
do('SterlingQuestDB.pos = SterlingQuestDB.pos or {}; SterlingQuestDB.pos.SterlingQuestTestSpot = { "CENTER", "CENTER", 150, -60 }; S.UI_SetScale(1.0)')
spot = [float(v) for v in do('local p = SterlingQuestDB.pos.SterlingQuestTestSpot; return { p[3], p[4] }').values()]
check("a saved spot is converted by the size ratio", abs(spot[0] - 225) < 0.01 and abs(spot[1] + 90) < 0.01, spot)

do('S.UI_SetScale(1.4)'); before = corner(); do('NORMAL:Click()')
check("100% button: back to exactly 1", saved() == 1 and scale() == 1 and optscale() == 1, (saved(), scale(), optscale()))
check("100% button: slider and label follow", float(do('return SL:GetValue()')) == 1 and "100%" in label(), (do('return SL:GetValue()'), label()))
check("100% button: corner kept", all(abs(a - b) < 0.01 for a, b in zip(before, corner())), (before, corner()))

do('SlashCmdList.STERLINGQUEST("scale 1.8")'); tick(); tick()
check("/st scale 1.8 (beyond the slider): kept, not pulled back to the slider's 160%", saved() == 1.8 and scale() == 1.8, (saved(), scale()))
check("/st scale: the label shows it", "180%" in label(), label())
do('SlashCmdList.STERLINGQUEST("scale 1")')
check("/st scale 1 still the way back", saved() == 1 and scale() == 1, (saved(), scale()))

# the opacity slider still applies at once (it doesn't move anything)
do('MOUSEDOWN = true; SterlingQuestAlphaSlider:SetValue(0.6); MOUSEDOWN = false')
check("opacity applies while dragging, as before", abs(float(do('return MAIN:GetAlpha()')) - 0.6) < 0.001, do('return MAIN:GetAlpha()'))
check("no errors", P.errors() == 0, P.errors())
print("ALL OK" if ok else "SOME FAILED")
