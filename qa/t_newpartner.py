import sim, re, random
def clean(c): return re.sub(r"\|c\w{8}|\|r|\|T.-\|t ?", "", str(c))
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
random.seed(3)
R = sim.Player("Kaelith Emberfall", [(5000 + k, "Q%d" % k) for k in range(20)], random.sample(range(1, 3000), 450), account=ACC, level=38)
D = sim.Player("Tovak Stoneroot", [(6000 + k, "D%d" % k) for k in range(18)], random.sample(range(1, 3000), 420), account=ACC, level=39)
sim.pump(40)
# Tovak types Kaelith's name in the Add window: adds him and invites
D.lua('SlashCmdList.STERLINGQUEST("partner Kaelith Emberfall"); STQ_S = ...') if False else None
D.L.eval('function(S) SlashCmdList.STERLINGQUEST("partner Kaelith Emberfall"); S.Invite("Kaelith Emberfall") end')(D.S)
sim.pump(3)
shown = R.ev('SterlingQuestInvite ~= nil and SterlingQuestInvite:IsShown()')
check("Kaelith gets the invite prompt", shown)
if shown: R.lua('SterlingQuestInvite.yes:Click()')
def live(P, who): return P.L.eval('function(S) local s = S.snaps["%s"]; return s ~= nil and s.source == "live" end' % who)(P.S)
t = 0
while t < 180 and not (live(R, "Tovak Stoneroot") and live(D, "Kaelith Emberfall")): sim.pump(1); t += 1
rc = [clean(c) for c in R.chat()]; dc = [clean(c) for c in D.chat()]
check("Kaelith has Tovak's log", live(R, "Tovak Stoneroot"))
check("Tovak has Kaelith's log", live(D, "Kaelith Emberfall"))
check("nobody got muted", not any("Ignoring" in c for c in rc + dc), [c for c in rc + dc if "Ignoring" in c])
print("  took", t, "s")
for c in rc[-12:]: print("  R:", c)
for c in dc[-12:]: print("  D:", c)

# the real case: Tovak invites, Kaelith only accepts 8 minutes later (fight, away), and Tovak reloads in between
sim.reset() if False else None
R2 = sim.Player("Kaelith Emberfall", [(5000 + k, "Q%d" % k) for k in range(20)], random.sample(range(1, 3000), 450), account=ACC, level=38)
D2 = sim.Player("Tovak Stoneroot", [(6000 + k, "D%d" % k) for k in range(18)], random.sample(range(1, 3000), 420), account=ACC, level=39)
sim.pump(40)
D2.L.eval('function(S) S.Invite("Kaelith Emberfall") end')(D2.S)
sim.pump(480)
inv = D2.ev('SterlingQuestDB.invites and SterlingQuestDB.invites["Kaelith Emberfall"] ~= nil')
check("Tovak's invite is kept in saved data", inv)
check("Kaelith's prompt is still up 8 minutes later", R2.ev('SterlingQuestInvite ~= nil and SterlingQuestInvite:IsShown()'))
R2.lua('SterlingQuestInvite.yes:Click()')
t = 0
while t < 180 and not (live(R2, "Tovak Stoneroot") and live(D2, "Kaelith Emberfall")): sim.pump(1); t += 1
rc = [clean(c) for c in R2.chat()]; dc = [clean(c) for c in D2.chat()]
check("a late accept still pairs them: Kaelith has Tovak's log", live(R2, "Tovak Stoneroot"))
check("...and Tovak has Kaelith's", live(D2, "Kaelith Emberfall"))
check("nobody muted", not any("Ignoring" in c for c in rc + dc))
check("invite cleared after use", not D2.ev('SterlingQuestDB.invites["Kaelith Emberfall"] ~= nil'))
check("no Lua errors", R2.errors() == 0 and D2.errors() == 0)

# today's case after the reload: Kaelith has Tovak listed, Tovak lost the invite and doesn't have Kaelith.
R3 = sim.Player("Kaelith Emberfall", [(5000 + k, "Q%d" % k) for k in range(20)], random.sample(range(1, 3000), 450), account=ACC, level=38)
D3 = sim.Player("Tovak Stoneroot", [(6000 + k, "D%d" % k) for k in range(18)], random.sample(range(1, 3000), 420), account=ACC, level=39)
sim.pump(40)
R3.L.eval('function(S) S.AddPartner("Tovak Stoneroot", true); S.SyncWith("Tovak Stoneroot", "full") end')(R3.S)
sim.pump(30)
rc = [clean(c) for c in R3.chat()]; dc = [clean(c) for c in D3.chat()]
check("Tovak isn't told she's ignoring Kaelith", not any("Ignoring" in c for c in dc), dc)
check("Tovak is told Kaelith is trying to sync", any("trying to sync" in c for c in dc), dc)
check("Kaelith is told Tovak hasn't added him", any("hasn't added you" in c for c in rc), rc)
# Tovak adds Kaelith with + Add (adds and invites); Kaelith's copy answers by itself
D3.L.eval('function(S) SlashCmdList.STERLINGQUEST("partner Kaelith Emberfall"); S.Invite("Kaelith Emberfall") end')(D3.S)
t = 0
while t < 120 and not (live(R3, "Tovak Stoneroot") and live(D3, "Kaelith Emberfall")): sim.pump(1); t += 1
check("after she adds him, both have each other's log (%ds)" % t, live(R3, "Tovak Stoneroot") and live(D3, "Kaelith Emberfall"))
check("no Lua errors (case 3)", R3.errors() == 0 and D3.errors() == 0)
# A partner moves to a new PC: his list starts empty there, while mine still has him.
FRIEND = 'C_FriendList = { GetNumFriends = function() return 1 end, GetFriendInfoByIndex = function() return { name = "%s", connected = true } end }'
ME, HIM = "Kaelith Emberfall", "Tovak Stoneroot"
def tap(P, lose=()):
    # counts what a player sends by kind, and loses the first message of the kinds in "lose"
    P.out, P.lose, orig = {}, list(lose), P.L.globals().SEND
    def send(prefix, text, chan, target=None):
        kind = text.split("\t")[0]; P.out.setdefault(kind, []).append(text)
        if kind in P.lose: P.lose.remove(kind); return 0
        return orig(prefix, text, chan, target)
    P.L.globals().SEND = send
def call(P, code, *a): return P.L.eval("function(S, a, b, c) %s end" % code)(P.S, *a)
def said(P): P.lines = getattr(P, "lines", []) + [clean(c) for c in P.chat()]; return P.lines
def has(P, text): return any(text in c for c in said(P))
def count(P, text): return sum(text in c for c in said(P))
def listed(P, who): return call(P, "return S.FindPartner(a) ~= nil", who)
def prompt(P): return P.ev('SterlingQuestInvite ~= nil and SterlingQuestInvite:IsShown() == true')
def newpc(lose=(), wait=0):
    sim.reset()
    a = sim.Player(ME, [(5000 + k, "Q%d" % k) for k in range(8)], range(1, 60), account=ACC, level=39, pre=FRIEND % HIM)
    call(a, "S.AddPartner(a, true)", HIM); tap(a)
    b = sim.Player(HIM, [(6000 + k, "D%d" % k) for k in range(8)], range(1, 50), account=ACC, level=37, pre=FRIEND % ME); tap(b, lose)
    if wait: sim.pump(wait)
    return a, b
def both(a, b, most=90):
    t = 0
    while t < most and not (live(a, HIM) and live(b, ME)): sim.pump(1); t += 1
    return live(a, HIM) and live(b, ME)

# He presses Invite and that one message is lost
a, b = newpc(lose=["INV"])
call(b, "S.Invite(a)", ME); sim.pump(3); call(a, "S.RequestPartner(a)", HIM)
check("new PC, his invite got lost: linked anyway", both(a, b), (said(a), said(b)))
check("...he's told why", has(b, "already has you on their Sync list"), said(b))
check("...his invite is closed", not call(b, "return S.PendingInvite(a)", ME))
check("...no prompt on either side", not prompt(a) and not prompt(b))
check("...and offline strings can be signed both ways", call(a, "return S.KeyState(a)", HIM) == "signed" and call(b, "return S.KeyState(a)", ME) == "signed", (call(a, "return S.KeyState(a)", HIM), call(b, "return S.KeyState(a)", ME)))

# He presses Invite and it arrives: mine says yes for me, and tells me
a, b = newpc()
call(b, "S.Invite(a)", ME)
check("new PC, his invite arrives: linked", both(a, b))
check("I'm told it was accepted for me, once", count(a, "it's accepted for you") == 1, said(a))

# He does nothing: mine invites him
a, b = newpc(wait=40)
check("new PC, he does nothing: my Sterling invites him by itself", prompt(b) and has(a, "it's been sent an invite"), said(a))
check("he isn't added without clicking", not listed(b, ME))
sim.pump(1500)
check("one invite, however long he leaves it", len(a.out.get("INV", [])) == 1, a.out.get("INV"))
b.lua('SterlingQuestInvite.yes:Click()')
check("he accepts: linked", both(a, b))
check("signed both ways here too", call(a, "return S.KeyState(a)", HIM) == "signed" and call(b, "return S.KeyState(a)", ME) == "signed")
check("the prompt doesn't come back", not prompt(b))

# The reason survives until the sync gives up
a, b = newpc(wait=40)
said(a); a.lines = []
call(a, "S.RequestPartner(a)", HIM); sim.pump(20); call(a, 'S.SyncWith(a, "full")', HIM); sim.pump(70)
check("a sync he can't answer says he hasn't added me", has(a, "hasn't added you yet") and not has(a, "isn't the version"), said(a))
check("...and that he has an invite", has(a, "They have an invite from you"), said(a))
check("the Sync page's Last line fits it", "hasn't added you yet" in str(call(a, "return S.sync.lastEvent and (S.sync.lastEvent.text or S.sync.lastEvent[1]) or ''")), call(a, "return S.sync.lastEvent and S.sync.lastEvent.text"))

# Not now means no
b.lua('SterlingQuestInvite.no:Click()'); sim.pump(5)
check("'Not now' is remembered", call(a, "return S.FindPartner(a).saidNo", HIM) is True)
n = len(a.out.get("INV", []))
a.lua('ADVANCE(0)'); call(a, "S.InviteBack(S.FindPartner(a))", HIM); sim.pump(700); call(a, "S.InviteBack(S.FindPartner(a))", HIM); sim.pump(5)
check("no more invites by themselves after that", len(a.out.get("INV", [])) == n)
call(a, "S.Invite(a)", HIM)
check("inviting him yourself still works", len(a.out.get("INV", [])) == n + 1 and not call(a, "return S.FindPartner(a).saidNo", HIM))

# The Add window: Sent, then Resend after a minute, with the same code
a, b = newpc(lose=["INV"], wait=20)
call(a, "S.RemovePartner(a)", HIM); a.out.clear(); sim.pump(20)
btn = 'function() for _, r in ipairs(SterlingQuestAddPartner.rowsForTest) do if r.who == "%s" then return r.inv end end end' % ME
call(b, "S.UI_AddPartner(); SterlingQuestAddPartner.rowsForTest = SterlingQuestAddPartner.rows")
def button(): return b.L.eval("(function() local r = (%s)(); if not r then return 'no row' end return r:GetText() .. (r:IsEnabled() and '' or ' (off)') end)()" % btn)
check("the Add window offers Invite", button() == "Invite", button())
b.lua("(%s)():Click()" % btn)
check("then Sent", button() == "Sent (off)", button())
sim.pump(63)
check("a minute later Resend, by itself", button() == "Resend", button())
b.lua("(%s)():Click()" % btn); sim.pump(3)
check("sent again with the same code", len(b.out["INV"]) == 2 and b.out["INV"][0] == b.out["INV"][1], b.out.get("INV"))
check("it arrives this time", prompt(a))
sim.pump(63); b.lua("(%s)():Click()" % btn); sim.pump(3)
a.lua('SterlingQuestInvite.yes:Click()')
check("accepted", both(a, b))
sim.pump(3)
check("sent twice, one prompt", not prompt(a))

# Consent: nobody gets in without it
a, b = newpc(wait=40)
check("I had an invite open to him", call(a, "return S.PendingInvite(a)", HIM))
call(a, "S.RemovePartner(a)", HIM); b.lua('SterlingQuestInvite.yes:Click()'); sim.pump(20)
check("I remove him, then he accepts: he stays off my list", not listed(a, HIM), said(a))
a, b = newpc()
call(a, "S.RemovePartner(a)", HIM); call(b, "S.AddPartner(a, true)", ME); sim.pump(5); call(b, "S.RequestPartner(a)", ME); sim.pump(5)
check("someone I never invited isn't added", not listed(a, HIM) and has(a, "is trying to sync with you"), said(a))
a, b = newpc()
call(a, "S.RemovePartner(a)", HIM); call(a, 'S.Invites()[a] = { code = "123456", at = time() }', HIM)
a.fire("CHAT_MSG_ADDON", a.S.PREFIX, "REQ\t%d" % a.S.VERSION, "PARTY", HIM)
check("their sync to a whole party isn't a yes", not listed(a, HIM))
a.fire("CHAT_MSG_ADDON", a.S.PREFIX, "INVOK\t999999", "WHISPER", HIM)
check("a wrong code isn't a yes", not listed(a, HIM))
a.fire("CHAT_MSG_ADDON", a.S.PREFIX, "REQ\t%d" % a.S.VERSION, "WHISPER", HIM)
check("their sync to me is", listed(a, HIM))

# The name typed in lower case
a, b = newpc()
call(b, "S.Invite(a)", ME.lower()); sim.pump(1)
a.fire("CHAT_MSG_ADDON", a.S.PREFIX, b.out["INV"][0], "WHISPER", HIM)   # the game delivers it whatever the case
check("typed in lower case: linked too", both(a, b), said(b))
check("no Lua errors (new PC)", a.errors() == 0 and b.errors() == 0)
print("ALL OK" if ok else "FAILED")
