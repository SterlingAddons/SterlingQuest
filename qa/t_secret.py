# Battlegrounds hand add-ons "secret" values (chat text, names, spell ids); touching one throws.
# Sterling must skip them quietly instead of erroring on every system message (0.3.21.01).
import sim
ok = True
def check(name, cond, extra=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name + (("  " + str(extra)) if extra and not cond else ""))
    if not cond: ok = False
ACC = 'SterlingQuestAccountDB = { welcomed = true, tour = true, hints = { catchup = true, path = true, sessions = true, sync = true }, told = { Questie = true, TomTom = true } }'
R = sim.Player("Kaelith Emberfall", [(188, "Tiger Mastery")], [185], account=ACC)
# a stand-in for the game's secret strings: says it's a string, errors on any use, and issecretvalue knows it
R.lua('''
SECRETS = setmetatable({}, { __mode = "k" })
local function boom() error("attempt to index a secret string value") end
function MAKESECRET() local s = setmetatable({}, { __index = boom, __concat = boom, __eq = boom, __len = boom, __tostring = function() return "<secret>" end }); SECRETS[s] = true; return s end
local realType = type
type = function(v) if SECRETS[v] then return "string" end return realType(v) end
issecretvalue = function(v) return SECRETS[v] == true end
''')
before = R.errors()
R.lua('for i = 1, 20 do FIRE("CHAT_MSG_SYSTEM", MAKESECRET()) end')
check("20 secret system messages: no errors", R.errors() == before, R.errors() - before)
R.lua('Sterling.pending["Brannoc Ashvale"] = { mode = "quick", at = GetTime() }; FIRE("CHAT_MSG_SYSTEM", MAKESECRET()); Sterling.pending["Brannoc Ashvale"] = nil')
check("  even with a sync waiting", R.errors() == before)
R.lua('FIRE("CHAT_MSG_ADDON", "SterlingQuest", MAKESECRET(), "WHISPER", MAKESECRET())')
check("secret addon message skipped", R.errors() == before)
R.lua('if Sterling.RecordStart then Sterling.RecordStart() end')
R.lua('FIRE("UNIT_SPELLCAST_SUCCEEDED", "player", MAKESECRET(), MAKESECRET())')
check("secret spell cast skipped while recording", R.errors() == before)
check("IsSecret sees it", R.L.eval('function() return Sterling.IsSecret(1, "a", MAKESECRET()) end')() is True)
check("IsSecret: plain values aren't", R.L.eval('function() return Sterling.IsSecret(1, "a", nil) end')() is False)
print("ALL OK" if ok else "SOME FAILED")
