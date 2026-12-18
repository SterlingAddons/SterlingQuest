-- Sterling Quest Sync: catch-up plans and quest sharing hints, built on Questie's database.
--   S.CatchupZones(partner)        zones where they finished (or hold) quests you haven't done
--   S.CatchupPlan(partner, zone)   those quests grouped: ready / in your log / locked behind a quest / level / not for you
--   S.CatchupStart(partner, zone)  turns the plan into a Path (pick-ups, then turn-ins)
--   S.ShareCandidates(partner)     what they could share with you, and you with them, when grouped
local ADDON, S = ...
local msg = S.msg

---------------------------------------------------------------------------
-- Questie access (everything through pcall; Questie may be missing or not ready yet)
---------------------------------------------------------------------------
local function mod(name)
    if type(QuestieLoader) ~= "table" or not QuestieLoader.ImportModule then return nil end

    local ok, m = pcall(QuestieLoader.ImportModule, QuestieLoader, name)

    if ok and type(m) == "table" then return m end
end

local function qdb() local db = mod("QuestieDB"); if db and db.QueryQuestSingle then return db end end
function S.HasQuestie() return qdb() ~= nil end

-- One field of a quest from Questie's database (nil when Questie isn't there)
local function Q(qid, key)
    local db = qdb(); if not db then return nil end
    local ok, v = pcall(db.QueryQuestSingle, qid, key)

    if ok then return v end
end

-- One field of an NPC from Questie's database
local function NPC(id, key)
    local db = qdb(); if not (db and db.QueryNPCSingle) then return nil end
    local ok, v = pcall(db.QueryNPCSingle, id, key); if ok then return v end
end

-- One field of a world object from Questie's database
local function OBJ(id, key)
    local db = qdb(); if not (db and db.QueryObjectSingle) then return nil end
    local ok, v = pcall(db.QueryObjectSingle, id, key); if ok then return v end
end

-- Test mode: Questie's own checks read your real character, so judge by the made-up done list instead
local function testMissing(qid)
    local pre = Q(qid, "preQuestSingle"); local grp = Q(qid, "preQuestGroup")

    if type(pre) == "table" and #pre > 0 then
        local any = false

        for _, preQid in ipairs(pre) do if S.IsFlaggedDone(preQid) then any = true end end

        if not any then return pre[1] end
    end

    if type(grp) == "table" then for _, preQid in ipairs(grp) do if preQid > 0 and not S.IsFlaggedDone(preQid) then return preQid end end end
end

-- Can you pick this quest up now? (Questie's own check; test mode judges by prerequisites only)
local function doable(qid)
    if S.testMode then return testMissing(qid) == nil end

    local db = qdb(); if not (db and db.IsDoable) then return nil end
    local ok, v = pcall(db.IsDoable, qid); if ok then return v and true or false end
end

-- Questie's brief reason a quest isn't available to you ("Unavailable: Profession missing"), and its state.
-- Questie 12.21 (the Forever build) takes (questId, returnText, returnBrief, withRequirements), older ones (questId, debugPrint, returnText,
-- returnBrief): true, true, true gets the brief text from both. With returnText false, 12.21 gives "".
local function whyNot(qid)
    if S.testMode then return testMissing(qid) and "Unavailable: Incomplete pre-quest" or "Available" end

    local db = qdb(); if not (db and db.IsDoableVerbose) then return nil end
    local ok, text, _, state = pcall(db.IsDoableVerbose, qid, true, true, true)

    if ok then return text, state end
end

-- The world map (uiMapID) for one of Questie's zone ids
local function uiMapFor(areaId)
    local zone = mod("ZoneDB")

    if not (zone and zone.GetUiMapIdByAreaId and areaId) then return nil end

    local ok, v = pcall(zone.GetUiMapIdByAreaId, zone, areaId); if ok then return v end
end

-- The zone a sub-area belongs to, so caves and towns group with their zone
local function parentZone(areaId)
    local zone = mod("ZoneDB")

    if not (zone and zone.GetParentZoneId and areaId) then return areaId end

    local ok, v = pcall(zone.GetParentZoneId, zone, areaId); if ok and v then return v end

    return areaId
end

-- A map's name from the game, if it has one
local function mapName(uiMap)
    if uiMap and C_Map and C_Map.GetMapInfo then local ok, info = pcall(C_Map.GetMapInfo, uiMap); if ok and info and info.name then return info.name end end

    return nil
end

-- A name for an area with no world map of its own (dungeons, class or event quest groups):
-- Questie's zone names first (it also says which are dungeons), then the game's area table,
-- then Questie's quest categories (negative ids, like Hunter or Seasonal).
local function areaName(areaId)
    local l = mod("l10n")

    if l and type(l.zoneLookup) == "table" then
        for cont, list in pairs(l.zoneLookup) do
            local n = type(list) == "table" and list[areaId]

            if type(n) == "string" and n ~= "" then return n .. (cont == 9 and " (dungeon)" or "") end
        end
    end

    if C_Map and C_Map.GetAreaInfo and areaId and areaId > 0 then
        local ok, n = pcall(C_Map.GetAreaInfo, areaId); if ok and type(n) == "string" and n ~= "" then return n end
    end

    if l and type(l.questCategoryLookup) == "table" then
        local n = l.questCategoryLookup[areaId]; if type(n) == "string" and n ~= "" then return n .. " quests" end
    end

    return nil
end

S.CatchupAreaName = areaName

local function name(qid) return S.QuestName(qid) end

-- Where a quest starts / ends: npc or object name plus one spawn (areaId, x, y)
local function spot(by)
    if type(by) ~= "table" then return nil end

    local npcs, objs = by[1], by[2]
    local id = type(npcs) == "table" and npcs[1]
    local nm, spawns = nil, nil

    if id then nm, spawns = NPC(id, "name"), NPC(id, "spawns") end
    if not nm then
        id = type(objs) == "table" and objs[1]

        if id then nm, spawns = OBJ(id, "name"), OBJ(id, "spawns") end
    end

    if not nm then return nil end

    local area, x, y

    if type(spawns) == "table" then
        for a, list in pairs(spawns) do
            if type(list) == "table" and list[1] and list[1][1] and list[1][1] > 0 then area, x, y = a, list[1][1], list[1][2]; break end
        end
    end

    return { name = nm, area = area, x = x, y = y, map = uiMapFor(area) }
end

function S.PrereqSpot(qid) return spot(Q(qid, "startedBy")) end
function S.QuestieNPC(id, key) return NPC(id, key) end

-- Zone key for a quest: the parent area id from zoneOrSort, else the quest giver's zone. nil = unknown.
local function zoneOf(qid)
    local zone = Q(qid, "zoneOrSort")

    if type(zone) == "number" and zone > 0 then return parentZone(zone) end

    local s = spot(Q(qid, "startedBy"))

    if s and s.area then return parentZone(s.area) end

    return nil
end

-- Test mode only: real Horde-or-shared quest ids from Questie, by zone. all = every quest in that zone,
-- otherwise up to `few` per zone, levels `maxLvl` and under. Returns { [areaId] = { qid, ... } }.
function S.TestQuestPicks(zones, few, maxLvl)
    local out = {}

    if not S.HasQuestie() then return out end

    local want = {}

    for area, all in pairs(zones) do want[area] = all; out[area] = {} end

    -- Is a quest open to Horde races? Questie stores races as bit flags
    local function horde(r)   -- Orc 2, Undead 16, Tauren 32, Troll 128
        if not r or r == 0 then return true end

        for _, b in ipairs({ 2, 16, 32, 128 }) do if math.floor(r / b) % 2 == 1 then return true end end

        return false
    end

    for qid = 1, 12000 do
        local zone = Q(qid, "zoneOrSort")

        if type(zone) == "number" and zone > 0 then
            local area = parentZone(zone)
            local all = want[area]

            if all ~= nil and (all or #out[area] < few) then
                local lvl = Q(qid, "requiredLevel") or 0

                if horde(Q(qid, "requiredRaces")) and (all or lvl <= maxLvl) then out[area][#out[area] + 1] = qid end
            end
        end
    end

    return out
end

---------------------------------------------------------------------------
-- Catch-up: quests a partner has done (or holds) that you haven't
---------------------------------------------------------------------------
local cache = {}

-- A cheap fingerprint of your finished quests, so the zone list is only rebuilt when it changes
local function myStamp()
    local n = 0

    for _ in pairs(S.completed or {}) do n = n + 1 end
    for _ in pairs(S.log or {}) do n = n + 1 end

    return n
end

-- How many levels under you a quest can be before the game shows it grey, or nil when the client doesn't say
local function greyRange()
    for _, fnName in ipairs({ "UnitQuestTrivialLevelRange", "GetQuestGreenRange" }) do
        local fn = _G[fnName]

        if type(fn) == "function" then
            local ok, range = pcall(fn, "player")

            if ok and type(range) == "number" and range > 0 then return range end
        end
    end
end

-- Is this quest grey for you? No when Questie doesn't know its level (or it scales with yours).
local function isGrey(qid, myLevel, range)
    local level = Q(qid, "questLevel")

    return type(level) == "number" and level > 0 and myLevel - level > range
end

-- A quest level in the game's difficulty colour, as "|cffrrggbb": red, orange, yellow, green or grey, like the quest log.
-- The game's GetQuestDifficultyColor when it has one, else the same steps with its grey range. nil for no level (scales).
function S.QuestLevelColor(level)
    if type(level) ~= "number" or level <= 0 then return nil end

    local color

    if type(GetQuestDifficultyColor) == "function" then
        local ok, c = pcall(GetQuestDifficultyColor, level)

        if ok and type(c) == "table" and type(c.r) == "number" then color = c end
    end

    if not color then
        local diff, range = level - (UnitLevel("player") or 0), greyRange()

        if diff >= 5 then color = { r = 1, g = .1, b = .1 }
        elseif diff >= 3 then color = { r = 1, g = .5, b = .25 }
        elseif diff >= -2 then color = { r = 1, g = .82, b = 0 }
        elseif not range or -diff <= range then color = { r = .25, g = .75, b = .25 }
        else color = { r = .5, g = .5, b = .5 } end
    end

    return ("|cff%02x%02x%02x"):format(math.floor(color.r * 255 + .5), math.floor(color.g * 255 + .5), math.floor(color.b * 255 + .5))
end

-- Marks the listed quests this one needs first, all the way up its chain. Every quest of preQuestGroup is needed;
-- any one of preQuestSingle will do, so none of those once you've done one.
local function markNeeded(qid, listed, needed, depth)
    if depth > 30 then return end

    local grp, pre = Q(qid, "preQuestGroup"), Q(qid, "preQuestSingle")
    local wants = {}

    if type(grp) == "table" then for _, preQid in ipairs(grp) do wants[#wants + 1] = preQid end end
    if type(pre) == "table" then
        local doneOne = false

        for _, preQid in ipairs(pre) do if preQid > 0 and S.IsFlaggedDone(preQid) then doneOne = true end end

        if not doneOne then for _, preQid in ipairs(pre) do wants[#wants + 1] = preQid end end
    end

    for _, preQid in ipairs(wants) do
        if preQid > 0 and listed[preQid] and not needed[preQid] then
            needed[preQid] = true

            markNeeded(preQid, listed, needed, depth + 1)
        end
    end
end

-- Zones: { { key=areaId, name=, map=uiMapId, quests={qid,...}, count= }, ... } sorted by name
function S.CatchupZones(partner)
    local snap = partner and S.snaps[partner]

    if not snap then return {} end
    if not S.HasQuestie() then return nil end

    S.Refresh()

    local hideGrey, hideUnavailable = S.Opt("catchupHideGrey", false), S.Opt("catchupHideUnavailable", false)
    local options = tostring(S.Opt("catchupLog", false)) .. ":" .. tostring(hideGrey) .. ":" .. tostring(hideUnavailable)
    local myLevel = UnitLevel("player") or 0
    local stamp = (snap.seq or 0) .. ":" .. myStamp() .. ":" .. myLevel .. ":" .. options
    local c = cache[partner]

    if c and c.stamp == stamp then return c.zones end

    local byZone = {}
    local range = hideGrey and greyRange()
    local reach = {}
    local listed, grey, needed = {}, {}, {}

    -- Lists one of the partner's quests, unless you've done it already or Options leave it out. Never one in your log.
    local function consider(qid)
        if S.IsFlaggedDone(qid) then return end
        if hideUnavailable and S.CatchupUnavailable(qid, reach, myLevel) then return end

        listed[qid] = true

        if range and not S.log[qid] and isGrey(qid, myLevel, range) then grey[qid] = true end
    end

    for qid in pairs(snap.completed or {}) do consider(qid) end

    -- quests they only picked up (not turned in) stay out unless you ask for them in Options
    if S.Opt("catchupLog", false) then
        for qid in pairs(snap.log or {}) do if not (snap.completed and snap.completed[qid]) then consider(qid) end end
    end

    -- a grey quest stays when a listed quest that isn't grey needs it first: the start of a long chain shows where to begin
    if next(grey) then for qid in pairs(listed) do if not grey[qid] then markNeeded(qid, listed, needed, 0) end end end

    for qid in pairs(listed) do
        local zone = (needed[qid] or not grey[qid]) and zoneOf(qid)

        if zone then
            byZone[zone] = byZone[zone] or {}
            byZone[zone][#byZone[zone] + 1] = qid
        end
    end

    local zones = {}

    for area, list in pairs(byZone) do
        local map = uiMapFor(area)

        table.sort(list)

        zones[#zones + 1] = { key = area, map = map, name = mapName(map) or areaName(area) or ("Zone " .. area), quests = list, count = #list }
    end

    table.sort(zones, function(a, b) return a.name < b.name end)

    cache[partner] = { stamp = stamp, zones = zones, plans = {} }

    return zones
end

-- The zone in this list you're standing in, if any. The game often reports a smaller map than the
-- zone's own (a city, a cave, a floor), so walk up the parent maps, then fall back to the zone name.
function S.CatchupHere(zones)
    if not zones then return nil end

    local byMap, byName = {}, {}

    for _, zone in ipairs(zones) do
        if zone.map then byMap[zone.map] = byMap[zone.map] or zone end

        byName[(zone.name:gsub(" %(dungeon%)$", "")):lower()] = zone
    end

    local m = C_Map and C_Map.GetBestMapForUnit and C_Map.GetBestMapForUnit("player")

    for _ = 1, 6 do
        if not m or m == 0 then break end
        if byMap[m] then return byMap[m] end

        local ok, info = pcall(C_Map.GetMapInfo, m)

        if not (ok and info) then break end
        if info.name and byName[info.name:lower()] then return byName[info.name:lower()] end
        if info.mapType and info.mapType <= 2 then break end   -- continent or wider: stop climbing

        m = info.parentMapID
    end

    for _, fn in ipairs({ GetRealZoneText, GetZoneText }) do
        local n = fn and fn()

        if n and n ~= "" and byName[n:lower()] then return byName[n:lower()] end
    end

    return nil
end

-- The plan for one zone. Returns { groups = { {key, title, items={...}} }, total=, theirs=, mine= }
-- item: { qid, name, state, why, after (quest name), level, giver (spot), turnin (spot), inLog }
local STATE_ORDER = { ready = 1, inlog = 2, locked = 3, level = 4, other = 5 }

-- Questie's brief reasons ("Unavailable: Exclusive quest completed") in plain words
local PLAIN = { ["exclusive quest completed"] = "another quest replaced it", ["exclusive quest in quest log"] = "you took a different quest instead",
    ["class requirement"] = "wrong class", ["race requirement"] = "wrong race", ["profession missing"] = "needs a profession", ["profession skill"] = "needs more profession skill",
    ["profession rank"] = "needs a higher profession rank", ["event inactive"] = "holiday quest, not active now", ["automatically blacklisted"] = "Questie hides this one",
    ["disabling quest is active"] = "blocked by a quest in your log", ["disabling quest already turned in"] = "blocked by a quest you finished", ["incomplete pre-quest"] = "needs an earlier quest",
    ["incomplete pre-quest group"] = "needs earlier quests", ["reputation requirement"] = "needs reputation" }
-- Questie's "Unavailable: reason" text without the prefix, for showing in the list
function S.PlainReason(text)
    if type(text) ~= "string" or text == "" then return "not available to you" end

    local r = text:gsub("^[^:]*:%s*", "")

    return PLAIN[r:lower()] or r
end

-- Questie's reasons that an earlier quest clears; any other reason it names stays after that quest is done
local PREREQ_REASONS = { ["incomplete pre-quest"] = true, ["incomplete pre-quest group"] = true }

-- Class ids by the game's class token. Questie's requiredClasses has bit 2^(id - 1) set for each class allowed.
local CLASS_IDS = { WARRIOR = 1, PALADIN = 2, HUNTER = 3, ROGUE = 4, PRIEST = 5, DEATHKNIGHT = 6, SHAMAN = 7, MAGE = 8, WARLOCK = 9, MONK = 10, DRUID = 11,
    DEMONHUNTER = 12, EVOKER = 13 }

-- Can a character of this class (a token like "DRUID") take the quest? Yes when the quest has no class limit or the class is unknown.
local function classOK(qid, classToken)
    local flags = Q(qid, "requiredClasses")
    local id = classToken and CLASS_IDS[classToken]

    if type(flags) ~= "number" or flags <= 0 or not id then return true end

    return math.floor(flags / 2 ^ (id - 1)) % 2 == 1
end

-- Can your race take the quest? Asks Questie, which knows WoW Forever's own races; yes when it can't tell.
local function raceOK(qid)
    local flags = Q(qid, "requiredRaces")

    if type(flags) ~= "number" or flags <= 0 then return true end

    local player = mod("QuestiePlayer")

    if not (player and player.HasRequiredRace) then return true end

    local ok, v = pcall(player.HasRequiredRace, flags)

    return not ok or v ~= false
end

-- Class names by token, and tokens by class id, for naming who a quest is for
local CLASS_NAMES =
{
    WARRIOR = "Warrior", PALADIN = "Paladin", HUNTER = "Hunter", ROGUE = "Rogue", PRIEST = "Priest", DEATHKNIGHT = "Death Knight", SHAMAN = "Shaman",
    MAGE = "Mage", WARLOCK = "Warlock", MONK = "Monk", DRUID = "Druid", DEMONHUNTER = "Demon Hunter", EVOKER = "Evoker"
}

local CLASS_BY_ID = {}

for token, id in pairs(CLASS_IDS) do CLASS_BY_ID[id] = token end

-- Race names by Questie's race bit (2^PlayableRaceBit, from QuestieDB.raceKeys), WoW Forever's Skyborne included
local RACE_BITS =
{
    { 1, "Human" }, { 2, "Orc" }, { 4, "Dwarf" }, { 8, "Night Elf" }, { 16, "Undead" }, { 32, "Tauren" }, { 64, "Gnome" }, { 128, "Troll" }, { 256, "Goblin" },
    { 512, "Blood Elf" }, { 1024, "Draenei" }, { 2097152, "Worgen" }, { 8388608, "Pandaren" }, { 16777216, "Pandaren" }, { 33554432, "Pandaren" },
    { 4294967296, "High Order Skyborne" }, { 8589934592, "Windshaper Skyborne" }
}

-- "Warrior only", "Hunter or Druid only", "Paladin, Priest or Mage only"; nil for no names or more than three
local function onlyText(names)
    if #names == 0 or #names > 3 then return nil end
    if #names == 1 then return names[1] .. " only" end

    return table.concat(names, ", ", 1, #names - 1) .. " or " .. names[#names] .. " only"
end

-- Who a quest is for by class, as "Warrior only", or nil when it has no class limit
local function classText(qid)
    local flags = Q(qid, "requiredClasses")

    if type(flags) ~= "number" or flags <= 0 then return nil end

    local names = {}

    for id, token in ipairs(CLASS_BY_ID) do if math.floor(flags / 2 ^ (id - 1)) % 2 == 1 then names[#names + 1] = CLASS_NAMES[token] end end

    return onlyText(names)
end

-- Who a quest is for by race, as "Alliance only" or "Night Elf only", or nil when it has no race limit (or too many to name).
-- Plain arithmetic, so the Skyborne bits past 32 work too.
local function raceText(qid)
    local flags = Q(qid, "requiredRaces")

    if type(flags) ~= "number" or flags <= 0 then return nil end

    local db = qdb(); local keys = db and db.raceKeys

    if type(keys) == "table" and flags == keys.ALL_ALLIANCE then return "Alliance only" end
    if type(keys) == "table" and flags == keys.ALL_HORDE then return "Horde only" end

    local names, seen = {}, {}

    for _, race in ipairs(RACE_BITS) do
        if math.floor(flags / race[1]) % 2 == 1 and not seen[race[2]] then seen[race[2]] = true; names[#names + 1] = race[2] end
    end

    return onlyText(names)
end

-- The profession a quest needs, from Questie: "Blacksmithing only", or with needSkill "needs Blacksmithing 150". nil when Questie can't name it.
local function professionText(qid, needSkill)
    local skill = Q(qid, "requiredSkill")
    local professions = mod("QuestieProfessions")

    if type(skill) ~= "table" or not (professions and professions.GetProfessionName) then return nil end

    local ok, profName = pcall(professions.GetProfessionName, professions, skill[1])

    if not ok or type(profName) ~= "string" or profName == "" then return nil end
    if needSkill then return "needs " .. profName .. ((type(skill[2]) == "number" and skill[2] > 0) and (" " .. skill[2]) or "") end

    return profName .. " only"
end

-- Questie's reason without the "Unavailable:" prefix, in lower case, for looking up
local function briefReason(text)
    if type(text) ~= "string" then return nil end

    local r = text:gsub("^[^:]*:%s*", "")

    return r:lower()
end

-- Questie's brief reason, named more closely where the quest's data says more ("Warrior only", "Blacksmithing only"), or nil
local function namedReason(qid, brief)
    if brief == "class requirement" then return classText(qid) end
    if brief == "race requirement" then return raceText(qid) end
    if brief == "profession missing" then return professionText(qid, false) end
    if brief == "profession skill" then return professionText(qid, true) end
end

-- Why you can never take this quest, whatever you do first (wrong class or race, a profession, another quest
-- replaced it), or nil. A missing earlier quest counts when that one is out of reach too, so a class chain
-- stays out even where only its first quest carries the class. memo keeps answers for one plan.
local function outOfReach(qid, depth, memo)
    if S.testMode or depth > 4 then return nil end
    if memo[qid] ~= nil then return memo[qid] or nil end

    memo[qid] = false

    local why

    if not classOK(qid, select(2, UnitClass("player"))) then why = classText(qid) or "wrong class"
    elseif not raceOK(qid) then why = raceText(qid) or "wrong race"
    elseif not S.IsFlaggedDone(qid) and not S.log[qid] and doable(qid) == false then
        local text = whyNot(qid)
        local brief = briefReason(text)

        if brief and PLAIN[brief] and not PREREQ_REASONS[brief] then why = namedReason(qid, brief) or S.PlainReason(text)
        else
            -- every quest in the group is needed, so one out of reach is enough
            local grp = Q(qid, "preQuestGroup")

            if type(grp) == "table" then
                for _, preQid in ipairs(grp) do if not why and preQid > 0 and not S.IsFlaggedDone(preQid) then why = outOfReach(preQid, depth + 1, memo) end end
            end

            -- any one of the single prerequisites will do, so all of them must be out of reach
            local pre = Q(qid, "preQuestSingle")

            if not why and type(pre) == "table" and #pre > 0 then
                local first, all = nil, true

                for _, preQid in ipairs(pre) do
                    local preWhy = preQid > 0 and not S.IsFlaggedDone(preQid) and outOfReach(preQid, depth + 1, memo)

                    if preWhy then first = first or preWhy else all = false end
                end

                if all then why = first end
            end
        end
    end

    memo[qid] = why or false

    return why
end

-- Why you can never take this quest ("wrong class", "needs a profession"...), or nil. Pass the same memo for many quests.
function S.QuestOutOfReach(qid, memo) return outOfReach(qid, 0, memo or {}) end

-- The first earlier quest this one needs that you haven't done, or nil
local function firstMissing(qid)
    local pre = Q(qid, "preQuestSingle"); local grp = Q(qid, "preQuestGroup")

    for _, set in ipairs({ type(pre) == "table" and pre or {}, type(grp) == "table" and grp or {} }) do
        for _, preQid in ipairs(set) do if preQid > 0 and not S.IsFlaggedDone(preQid) then return preQid end end
    end
end

-- Would Catch-up list this quest under "Not available to you"? The same steps S.CatchupPlan takes: not in your log, and
-- either out of reach, or not above your level, not doable and not waiting on an earlier quest. memo as for S.QuestOutOfReach.
function S.CatchupUnavailable(qid, memo, myLevel)
    if S.log[qid] then return false end
    if outOfReach(qid, 0, memo or {}) then return true end
    if (Q(qid, "requiredLevel") or 0) > (myLevel or UnitLevel("player") or 0) then return false end

    return not doable(qid) and firstMissing(qid) == nil
end

-- The catch-up plan for one zone: the partner's quests you haven't done, sorted into groups
function S.CatchupPlan(partner, zoneKey)
    local zones = S.CatchupZones(partner)

    if not zones then return nil end

    local c = cache[partner]

    if c and c.plans[zoneKey] then return c.plans[zoneKey] end

    local zone

    for _, z in ipairs(zones) do if z.key == zoneKey then zone = z end end

    if not zone then return nil end

    local snap = S.snaps[partner]
    local myLevel = UnitLevel("player") or 0
    local zoneKeyName = zone.name
    local items = {}
    local reach = {}

    for _, qid in ipairs(zone.quests) do
        local item = { qid = qid, name = name(qid), level = Q(qid, "requiredLevel") or 0, qlevel = Q(qid, "questLevel") or 0 }

        item.giver = spot(Q(qid, "startedBy")); item.turnin = spot(Q(qid, "finishedBy"))
        item.theirs = snap.completed[qid] and "done" or (snap.log[qid] and "log") or nil

        -- a quest you can never take says so even when it's above your level
        local never = not S.log[qid] and outOfReach(qid, 0, reach)

        if S.log[qid] then item.state = "inlog"; item.why = S.log[qid].complete and "ready to turn in" or "in your log"
        elseif never then item.state = "other"; item.why = never
        elseif item.level > myLevel then item.state = "level"; item.why = "needs lvl " .. item.level
        else
            local ok = doable(qid)

            if ok then item.state = "ready"
            else
                local text, st = whyNot(qid)
                local missing = firstMissing(qid)

                if missing then
                    item.state = "locked"; item.after = name(missing); item.afterId = missing

                    local mz = zoneOf(missing); local mzMap = mz and uiMapFor(mz); item.afterZone = (mzMap and mapName(mzMap)) or (mz and areaName(mz)) or nil

                    item.afterInLog = S.log[missing] ~= nil
                    item.why = "Prerequisite: " .. item.after .. (item.afterInLog and " (in your log)" or (item.afterZone and item.afterZone ~= zoneKeyName and (" (" .. item.afterZone .. ")") or ""))
                else item.state = "other"; item.why = S.PlainReason(text) end
            end
        end

        items[#items + 1] = item
    end

    table.sort(items, function(a, b)
        if STATE_ORDER[a.state] ~= STATE_ORDER[b.state] then return STATE_ORDER[a.state] < STATE_ORDER[b.state] end
        if a.level ~= b.level then return a.level < b.level end
        if a.qlevel ~= b.qlevel then return a.qlevel < b.qlevel end

        return a.name < b.name
    end)

    -- locked quests: after their prerequisite when it is in the same list
    local pos = {}

    for i, item in ipairs(items) do pos[item.qid] = i end

    local ordered, placed = {}, {}

    -- Puts a quest after the quest it follows, so chains read in order
    local function place(item, depth)
        if placed[item.qid] or depth > 8 then return end
        if item.afterId and pos[item.afterId] then place(items[pos[item.afterId]], depth + 1) end

        placed[item.qid] = true; ordered[#ordered + 1] = item
    end

    for _, item in ipairs(items) do place(item, 0) end

    -- chains: a locked quest whose prerequisite is in this list hangs off that quest instead of
    -- taking its own row; the prerequisite gets it.chain = { next, next, ... } in order
    local byId = {}

    for _, item in ipairs(ordered) do byId[item.qid] = item end
    for _, item in ipairs(ordered) do
        if item.state == "locked" and item.afterId and byId[item.afterId] then
            -- walk up to the first quest that stands on its own
            local root, hops = byId[item.afterId], 0

            while root.state == "locked" and root.afterId and byId[root.afterId] and hops < 8 do root = byId[root.afterId]; hops = hops + 1 end

            if root ~= item then root.chain = root.chain or {}; root.chain[#root.chain + 1] = item; item.inChain = true end
        end
    end

    local groups = {}
    local titles = { ready = "Ready now", inlog = "In your log", locked = "Needs another quest first", level = "Level too high", other = "Not available to you" }

    for _, key in ipairs({ "ready", "inlog", "locked", "level", "other" }) do
        local g = { key = key, title = titles[key], items = {} }

        for _, item in ipairs(ordered) do if item.state == key and not item.inChain then g.items[#g.items + 1] = item end end

        if #g.items > 0 then groups[#groups + 1] = g end
    end

    local theirs = 0

    for qid in pairs(snap.completed or {}) do if zoneOf(qid) == zoneKey then theirs = theirs + 1 end end

    local mine = 0

    for qid in pairs(S.completed or {}) do if zoneOf(qid) == zoneKey then mine = mine + 1 end end

    local plan = { zone = zone, groups = groups, ordered = ordered, total = #items, theirs = theirs, mine = mine }

    if c then c.plans[zoneKey] = plan end

    return plan
end

-- Where to do a quest's objectives: the middle of the spawns of its first mob, object or item source,
-- in this zone when there are spawns here. nil = Questie doesn't know (the step still shows, no arrow).
local function centroid(spawns, wantMap)
    if type(spawns) ~= "table" then return nil end

    local best

    for area, list in pairs(spawns) do
        if type(list) == "table" and #list > 0 then
            local map = uiMapFor(area)

            if not best or (map == wantMap and best.map ~= wantMap) then best = { area = area, list = list, map = map } end
        end
    end

    if not best then return nil end

    local sx, sy, n = 0, 0, 0

    for i, pt in ipairs(best.list) do
        if i > 40 then break end
        if type(pt) == "table" and pt[1] and pt[1] > 0 then sx, sy, n = sx + pt[1], sy + pt[2], n + 1 end
    end

    if n == 0 then return nil end

    return { map = best.map, x = sx / n, y = sy / n }
end

-- Questie's own normalised objective list for a quest (monsters, objects, items, kill credit, explore
-- events), plus the raw fields it builds from. Missing pieces just come back empty.
local function objectiveData(qid)
    local db = qdb()

    if db and db.GetQuest then
        local ok, q = pcall(db.GetQuest, qid)

        if ok and type(q) == "table" then
            local list = {}

            for _, o in ipairs(type(q.ObjectiveData) == "table" and q.ObjectiveData or {}) do if type(o) == "table" then list[#list + 1] = o end end

            if type(q.SpecialObjectives) == "table" then for _, o in pairs(q.SpecialObjectives) do if type(o) == "table" then list[#list + 1] = o end end end
            if #list > 0 then return list end
        end
    end

    -- older Questie: read the raw fields
    local list = {}
    local o = Q(qid, "objectives")

    if type(o) == "table" then
        for _, c in ipairs(type(o[1]) == "table" and o[1] or {}) do list[#list + 1] = { Type = "monster", Id = c[1], Text = c[2] } end
        for _, c in ipairs(type(o[2]) == "table" and o[2] or {}) do list[#list + 1] = { Type = "object", Id = c[1], Text = c[2] } end
        for _, c in ipairs(type(o[3]) == "table" and o[3] or {}) do list[#list + 1] = { Type = "item", Id = c[1], Text = c[2] } end
        for _, c in ipairs(type(o[5]) == "table" and o[5] or {}) do list[#list + 1] = { Type = "killcredit", IdList = c[1], Text = c[3] } end

        if type(o[6]) == "table" and next(o[6]) then list[#list + 1] = { Type = "spell" } end
        if type(o[4]) == "table" and o[4][1] then list[#list + 1] = { Type = "reputation" } end
    end

    local te = Q(qid, "triggerEnd")

    if type(te) == "table" then list[#list + 1] = { Type = "event", Text = te[1], Coordinates = te[2] } end

    local src = Q(qid, "requiredSourceItems")

    if type(src) == "table" then for _, id in ipairs(src) do list[#list + 1] = { Type = "item", Id = id } end end

    return list
end

-- Something to do between pick-up and turn-in? Questie's data first; for quests it has no objectives
-- for (common in Forever's own zones), a quest handed in to the same NPC that gave it almost always has.
local function hasObjectives(qid, item)
    if #objectiveData(qid) > 0 then return true end
    if item and item.giver and item.turnin and item.giver.name == item.turnin.name then return true end

    return false
end

-- Where an item drops: the spawns of the mobs and objects that carry it
local function itemSpawns(id)
    local db = qdb()

    if not (db and db.QueryItemSingle) then return {} end

    local out = {}
    local ok, drops = pcall(db.QueryItemSingle, id, "npcDrops")

    if ok and type(drops) == "table" then for i = 1, math.min(3, #drops) do out[#out + 1] = NPC(drops[i], "spawns") end end

    local ok2, odrops = pcall(db.QueryItemSingle, id, "objectDrops")

    if ok2 and type(odrops) == "table" then for i = 1, math.min(3, #odrops) do out[#out + 1] = OBJ(odrops[i], "spawns") end end

    return out
end

-- Where to do it, and what the first objective says.
local function objSpot(qid, wantMap)
    local text

    for _, o in ipairs(objectiveData(qid)) do
        text = text or o.Text

        local cands = {}

        if o.Type == "monster" and o.Id then cands[1] = NPC(o.Id, "spawns")
        elseif o.Type == "object" and o.Id then cands[1] = OBJ(o.Id, "spawns")
        elseif o.Type == "item" and o.Id then cands = itemSpawns(o.Id)
        elseif o.Type == "killcredit" and type(o.IdList) == "table" then for i = 1, math.min(3, #o.IdList) do cands[#cands + 1] = NPC(o.IdList[i], "spawns") end
        elseif o.Type == "event" then cands[1] = o.Coordinates end
        for _, candidate in ipairs(cands) do
            local c = centroid(candidate, wantMap)

            if c then c.text = o.Text or text; return c end
        end
    end

    return text and { text = text } or nil
end

-- Catch-up order: "theirs" (the order your partner finished them, 6.20+ partners) or "route" (shortest walk).
function S.CatchupOrder() return S.Opt("catchupOrder", "route") end

-- Turn the plan into stops: pick up, do (when it has objectives), turn in.
local function buildStops(plan, wantMap)
    local stops, byQ = {}, {}

    for _, item in ipairs(plan.ordered) do
        if item.state == "ready" or item.state == "inlog" or item.state == "locked" then
            local q = { it = item }
            local inLog = S.log[item.qid]
            local needDo = hasObjectives(item.qid, item) and not (inLog and inLog.complete)

            if not inLog then q.pick = { kind = "pickup", it = item, sp = item.giver, q = q } end
            if needDo then q.doit = { kind = "do", it = item, sp = objSpot(item.qid, wantMap), q = q } end

            q.turn = { kind = "turnin", it = item, sp = item.turnin, q = q }
            byQ[item.qid] = q
            stops[#stops + 1] = q
        end
    end

    return stops, byQ
end

-- Turns one planned stop (pick up, do, turn in) into a Path step
local function emitOne(leg, s)
    local item = s.it
    local step = { kind = s.kind, qid = item.qid, quest = item.name, npc = s.sp and s.sp.name or nil }

    if s.sp and s.sp.map and s.sp.x then step.map, step.x, step.y = s.sp.map, s.sp.x, s.sp.y end
    if s.kind == "deliver" then
        step.npc = (s.sp and s.sp.name or "?") .. " >> " .. (s.after and s.after.name or "?")

        if s.after and s.after.map and s.after.x then step.tmap, step.tx, step.ty = s.after.map, s.after.x, s.after.y end
    elseif s.kind == "do" then step.npc = s.sp and s.sp.text or nil
    end

    leg.steps[#leg.steps + 1] = step
end

-- Stops in order -> path steps. A pick-up followed straight away by that quest's turn-in (nothing to do
-- in between, like a delivery) becomes one PICK TURN step that walks you from giver to turn-in NPC.
local function emitAll(leg, seq)
    local i = 1

    while i <= #seq do
        local s, nx = seq[i], seq[i + 1]

        if s.kind == "pickup" and nx and nx.kind == "turnin" and nx.q == s.q and s.sp and nx.sp then
            emitOne(leg, { kind = "deliver", it = s.it, sp = s.sp, after = nx.sp }); i = i + 2
        else
            emitOne(leg, s); i = i + 1
        end
    end
end

-- Rough distance between two points, with other maps counted as far away
local function dist(a, b)
    if not (a and b and a.map and b.map and a.x and b.x) then return 500 end
    if a.map ~= b.map then return 1000 end

    local dx, dy = a.x - b.x, a.y - b.y

    return math.sqrt(dx * dx + dy * dy)
end

-- Shortest walk: always the nearest stop you're allowed to do next (pick up before doing before turning in,
-- and a locked quest only after the quest it needs is turned in).
local function routeOrder(leg, stops, byQ, here)
    local list, done = {}, {}

    for _, stop in ipairs(stops) do for _, k in ipairs({ "pick", "doit", "turn" }) do if stop[k] then list[#list + 1] = stop[k] end end end

    local seq = {}

    -- Can this stop be done yet? Turn-ins wait for the quest's objectives, follow-ups for their prerequisite
    local function ready(s)
        local q, item = s.q, s.it

        if s.kind == "pickup" then
            local pre = item.afterId and byQ[item.afterId]

            if pre and pre.turn and not done[pre.turn] then return false end

            return true
        end

        if s.kind == "do" then return not q.pick or done[q.pick] end
        if s.kind == "turnin" then return (not q.pick or done[q.pick]) and (not q.doit or done[q.doit]) end

        return true
    end

    local cur = here
    local order = { pickup = 1, ["do"] = 2, turnin = 3 }

    while true do
        local best, bd

        for _, s in ipairs(list) do
            if not done[s] and ready(s) then
                local d = dist(cur, s.sp)

                if not best or d < bd - 0.01 or (math.abs(d - bd) <= 0.01 and order[s.kind] < order[best.kind]) then best, bd = s, d end
            end
        end

        if not best then break end

        done[best] = true; seq[#seq + 1] = best

        if best.sp and best.sp.x then cur = best.sp end
    end

    emitAll(leg, seq)
end

-- Their order: quests in the order your partner finished them. Pick-ups from the same quest giver are
-- grabbed together; a quest that needs another one waits for it.
local function theirOrder(leg, stops, byQ, rank)
    local seq = {}

    for _, stop in ipairs(stops) do seq[#seq + 1] = stop end

    table.sort(seq, function(a, b)
        local ra, rb = rank[a.it.qid], rank[b.it.qid]

        if ra and rb then return ra < rb end
        if ra or rb then return ra ~= nil end

        return a.it.qid < b.it.qid
    end)

    local emitted, out = {}, {}

    local function put(s) if s and not emitted[s] then emitted[s] = true; out[#out + 1] = s end end

    -- Adds a quest's stops in the partner's order, with any prerequisite first
    local function doQuest(q, depth)
        if depth > 8 or emitted[q] then return end

        emitted[q] = true

        local pre = q.it.afterId and byQ[q.it.afterId]

        if pre then doQuest(pre, depth + 1) end
        if q.pick and not emitted[q.pick] then
            put(q.pick)

            -- grab everything else this quest giver has for you while you're there
            for _, o in ipairs(seq) do
                if o.pick and not emitted[o.pick] and o.it.state == "ready" and o.pick.sp and q.pick.sp and o.pick.sp.name == q.pick.sp.name then put(o.pick) end
            end
        end

        put(q.doit); put(q.turn)
    end

    for _, q in ipairs(seq) do doQuest(q, 0) end

    emitAll(leg, out)
end

-- Build a Path from the plan, in the chosen order.
function S.CatchupStart(partner, zoneKey, quiet)
    local plan = S.CatchupPlan(partner, zoneKey)

    if not plan then return false end

    local leg = { n = 1, title = plan.zone.name, sub = "Catching up to " .. S.PartnerLabel(partner), time = "", steps = {} }
    local stops, byQ = buildStops(plan, plan.zone.map)
    local snap = S.snaps[partner]
    local mode = S.CatchupOrder()

    if mode == "theirs" and not (snap and snap.ordered and snap.rank) then
        mode = "route"

        if not quiet then msg(S.PartnerLabel(partner) .. "'s Sterling doesn't send the order yet (needs 6.20). Using the shortest route instead.") end
    end

    if mode == "theirs" then theirOrder(leg, stops, byQ, snap.rank)
    else
        local m, x, y

        if S.PlayerPos then m, x, y = S.PlayerPos() end

        routeOrder(leg, stops, byQ, m and { map = m, x = x, y = y } or nil)
    end

    if #leg.steps == 0 then if not quiet then msg("Nothing to catch up on in " .. plan.zone.name .. ".") end return false end

    SterlingQuestDB.following = nil
    SterlingQuestDB.catchup = { who = partner, zone = zoneKey, name = plan.zone.name }
    S.catchupLabel = "Catching up to " .. S.PartnerLabel(partner) .. " in " .. plan.zone.name

    S.SetLegs({ leg })

    if S.MapSetSession then S.MapSetSession(nil) end
    if not quiet then msg(("Catch-up path: %d steps in %s, %s."):format(#leg.steps, plan.zone.name, mode == "theirs" and "in " .. S.PartnerLabel(partner) .. "'s order" or "shortest route")) end

    return true
end

-- After a /reload, rebuild the catch-up path once Questie is ready.
function S.CatchupRestore()
    local catchup = SterlingQuestDB.catchup

    if not catchup or SterlingQuestDB.following then return end
    if not S.HasQuestie() then return end
    if not S.CatchupStart(catchup.who, catchup.zone, true) then SterlingQuestDB.catchup = nil; S.catchupLabel = nil end
end

-- Forgets the catch-up that's being followed
function S.CatchupClear()
    SterlingQuestDB.catchup = nil; S.catchupLabel = nil
end

-- Open the world map on a zone (Questie draws the pins there).
function S.ShowZoneOnMap(uiMap)
    if not uiMap then return end
    if OpenWorldMap then pcall(OpenWorldMap, uiMap)
    elseif WorldMapFrame then pcall(function() if not WorldMapFrame:IsShown() then ToggleWorldMap() end; WorldMapFrame:SetMapID(uiMap) end) end
end

---------------------------------------------------------------------------
-- Group hints: what a grouped partner could share with you, and you with them
---------------------------------------------------------------------------
-- Does a quest's requirements look met for a partner, going by their snapshot and class?
local function theirDoable(qid, snap, classToken)
    if not classOK(qid, classToken) then return false, classText(qid) or "wrong class" end

    local lvl = Q(qid, "requiredLevel")

    if lvl and snap.level and snap.level > 0 and snap.level < lvl then return false, "needs lvl " .. lvl end

    local pre = Q(qid, "preQuestSingle")

    if type(pre) == "table" and #pre > 0 then
        local any = false

        for _, preQid in ipairs(pre) do if snap.completed[preQid] then any = true end end

        if not any then return false, "after " .. name(pre[1]) end
    end

    local grp = Q(qid, "preQuestGroup")

    if type(grp) == "table" then
        for _, preQid in ipairs(grp) do if preQid > 0 and not snap.completed[preQid] then return false, "after " .. name(preQid) end end
    end

    local ex = Q(qid, "exclusiveTo")

    if type(ex) == "table" then for _, eq in ipairs(ex) do if snap.completed[eq] or snap.log[eq] then return false, "they did " .. name(eq) .. " instead" end end end

    return true
end

-- Quests either of you could share with the other while grouped
function S.ShareCandidates(partner)
    local snap = S.snaps[partner]
    local out = { theirs = {}, mine = {} }

    if not snap then return out end

    S.Refresh()

    local questie = S.HasQuestie()
    local entry = S.FindPartner(partner)
    local partnerClass = entry and entry.class
    local reach = {}

    for qid, quest in pairs(snap.log or {}) do
        if not S.log[qid] and not S.IsFlaggedDone(qid) then
            local ok, why = true, nil

            if questie then
                local d = doable(qid)

                if d == false then
                    local text, st = whyNot(qid)

                    ok = false; why = outOfReach(qid, 0, reach) or S.PlainReason(text)

                    local lvl = Q(qid, "requiredLevel"); if lvl and (UnitLevel("player") or 0) < lvl then why = "needs lvl " .. lvl end
                end
            end

            out.theirs[#out.theirs + 1] = { qid = qid, name = (quest.title and quest.title ~= "" and quest.title) or name(qid), ok = ok, why = why }
        end
    end

    for qid, quest in pairs(S.log or {}) do
        if not snap.log[qid] and not (snap.completed and snap.completed[qid]) then
            local can = S.CanShare(qid)

            if can ~= false then
                local ok, why = true, nil

                if questie then ok, why = theirDoable(qid, snap, partnerClass) end

                out.mine[#out.mine + 1] = { qid = qid, name = quest.title or name(qid), ok = ok, why = why }
            end
        end
    end

    local function srt(a, b) if a.ok ~= b.ok then return a.ok end return a.name < b.name end

    table.sort(out.theirs, srt); table.sort(out.mine, srt)

    return out
end
