# Developer notes

Notes kept while building Sterling Quest Sync (formerly Sterling Quest Tracker) for WoW Forever: what the client allows, the Lua and UI traps that bit, how the tests work, and a version-by-version record of how each part of the add-on works. Names of players in examples are made up.

- Code: `Sterling/` (load order is in `Sterling.toc`).
- Tests: `qa/`. Run `bash qa/all.sh` (Python 3 with `lupa` and `Pillow`). `qa/fixtures/sterling-6.29/` is an old build used to test that old and new copies still sync.
- Releases: zipped `Sterling/` folder plus `release.json` (for WowUp) on the GitHub releases page. `python3 qa/zipcheck.py <zip>` checks a zip holds no runnable files.

## Code style

All Lua in `Sterling/` and `qa/` follows one style (Sterling code rules, Nov 2026):

- 4 spaces per indent level, spaces only (`.editorconfig`).
- A multi-line table's opening `{` goes on its own line (`local t =` then `{`); a call taking one becomes `f(` then `{`. Lua 5.1 refuses a line that starts with `(` after a call, so `f` then `({` isn't used.
- A blank line after every multi-line block's `end` / `}` / `until`, unless more closing follows (`end`, `else`, `elseif`, `}`, `)`).
- A statement that fits on one line (up to 160 characters) stays on one line.
- Lines in a block are grouped by how they start (`local`, `if`, `return`, calls, assignments), with a blank line between groups. A comment stays with the code below it.
- Never put code after a `--` comment on the same line.

- Local names say what they hold (`partner`, `snap`, `step`, `row`), not `p`, `sn`, `st`, `r`. Short names stay for loop counters and the usual pairs (`i`, `k, v`, `x, y`, `dx, dy`, `ok`). Shared names never change: `S.*` functions, saved variables, message tags, the Companion app's file fields. `qa/scopes.py` finds every local and its uses, so a rename can't touch anything else, and `qa/bytecode.sh` proves the file still compiles to the same code.
- A one-line comment above each function says what it's for.

`python3 qa/style.py Sterling/*.lua` applies it (formatting only: whitespace and line breaks, never the order of anything). `qa/t_style.py` (part of `all.sh`) fails if a file isn't formatted. To prove a change is formatting only, compare what the file compiles to: `diff <(qa/bytecode.sh old/Core.lua) <(qa/bytecode.sh Sterling/Core.lua)` must print nothing (needs `luac5.1`; the listing leaves out line numbers and local names).

## Versions

- Releases are `0.minor.patch` (0.3.17). Internal builds between releases add a fourth part, `0.3.17.01`, `0.3.17.02` ...; the next release drops it and bumps the patch (0.3.18). Only releases get a tag, a GitHub release and a `release.json`.
- Every older/newer check goes through `S.BuildOf(version)`: minor x 100000 + patch x 1000 + internal, so 0.3.17 = 317000 < 0.3.17.03 = 317003 < 0.3.18 = 318000 (up to 999 internal builds fit). The toc's `## X-Build` carries the same number. `qa/t_version.py` checks the order and that copies from before 0.3.17.01 (which ignore the fourth part) still read these versions.

## WoW Forever addon restrictions (confirmed Nov 11)

- Forever runs on the retail **Midnight** client with Midnight's addon rules.
- **The combat log is closed to addons.** `CombatLogGetCurrentEventInfo` does not exist; a probe got zero combat log events. Chat combat text is a protected string addons can show but not parse.
- Some values are "secret" in combat (health, threat, auras, enemy spells). Wrap aura reads in pcall and check `issecretvalue` when it exists.
- So anything built on "who hit what" (trap break attribution, resist detection from the log) is off the table. Decided: drop combat log features for now.
- Old global APIs missing here: `GetMerchantItemInfo` (use `C_MerchantFrame.GetItemInfo`), `GetSpellBookItemName/Info` (use `C_SpellBook`), `GetItemInfoInstant` (use `C_Item.GetItemInfoInstant`), `GetFactionInfo` (use `C_Reputation`), `GetPetHappiness`, `GetPetFoodTypes`, `GetPetLoyalty`, `EquipItemByName`, `ContainerIDToInventoryID` (use `C_Container`).
- **`EasyMenu` and `UIDropDownMenuTemplate` don't exist.** Right-click menus built on them silently do nothing. Sterling has its own menu (`S.ShowMenu(items, anchor)`, submenus via `menuList`, closes on outside click with `GLOBAL_MOUSE_DOWN`). Reuse it.
- `UNIT_HAPPINESS` fires constantly for every unit (player, pet, targettarget), so it's useless as a pet happiness signal.
- `UnitName("player")` returns only the first word for names with spaces ("Kaelith" for "Kaelith Emberfall"). Other players' addon messages carry the full name, and the group echoes your own addon messages back to you.

## Lua and client gotchas (all hit for real)

- **WoW runs Lua 5.1.** Test syntax with lupa's `lua51` runtime, not the default (5.4+ treats `goto` as reserved, 5.1 doesn't, and the reverse problems exist too).
- **A `local function` must be defined above every line that calls it.** Calling one defined further down is `nil` at runtime ("attempt to call a nil value"). Scan for this before every ship.
- **Never put code after a `--` comment on the same line.** In 5.82 a comment swallowed `ClearAllPoints` / `SetPoint` / `Show`, so the gold side line never drew.
- **`SetScript` replaces hooks.** If a shared builder has done `HookScript("OnShow", ...)`, a later `SetScript("OnShow", ...)` wipes it. Use `HookScript` on anything built by `Window()`.
- **Frames that overlap need their own layer:** `SetToplevel(true)` plus `Raise()` on show and mouse down, or two windows at the same strata draw through each other.
- **`PanelTabButtonTemplate` re-sizes tabs to their text** when shown or selected, a frame later. Re-apply your own widths after selecting and again on the next frame.
- **`UIPanelCloseButton`'s default OnClick hides its parent.** A close button that isn't a direct child of the window needs its own OnClick that hides the window.
- **A child frame always draws over its parent's own regions** (textures, font strings), whatever the draw layer.
- **`gsub` returns two values (string, count).** Passing `x:gsub(...)` straight into a function with a second parameter leaks the count in as that argument. Wrap it in parentheses: `f((x:gsub(...)))`. This blanked every Sterling objective's text until 5.29 (`safe()` took the count 0 as the max length).
- **`OnDoubleClick` only exists on Buttons.** Setting it on a plain Frame errors and aborts the rest of the build function.
- **Many old texture paths don't exist on this client** (old minimap pins, ping rings). Use `SetColorTexture`, `CreateLine`, or atlases via `SetAtlas` with a pcall and a fallback.
- **Custom textures:** 64x64, 32-bit uncompressed TGA with top-left origin (descriptor 0x28), written with our own Python (PIL). ImageMagick's TGA writer came out upside down. New texture files need a full game restart.
- **Lines:** use `CreateLine()` (native). The old rotated "TaxiFrame line" trick draws nothing here.
- **Map art:** `C_Map.GetMapArtLayers` / `GetMapArtLayerTextures` for base tiles; explored patches from `C_MapExplorationInfo.GetExploredMapTextures`. Unexplored patches have to come from a reveal table (Leatrix Maps data), keyed by **uiMapID**. This client renumbered art IDs, so art-ID keys don't match.
- **Race faces:** atlas `raceicon-<race>-male`. Skyborne (Forever-only race, looks like high/blood elves) is tried as `raceicon-skyborne-male` first, Blood Elf as the stand-in.
- **An empty multi-line EditBox has zero height**, so clicks miss it. Give it a minimum height, a visible field behind it, and focus it from the scroll frame's OnMouseDown.
- **Backdrop frames default to white** unless you set `SetBackdropColor`.
- **Colour picker:** retail uses `ColorPickerFrame:SetupColorPickerAndShow(info)` (`swatchFunc`, `opacityFunc`, `cancelFunc`, `GetColorAlpha`). Older clients use `.func` / `.opacityFunc` / `.cancelFunc` plus `ShowUIPanel`, with opacity inverted.
- **Addon messages:** `C_ChatInfo.SendAddonMessage`, about 255 bytes each, roughly 3 a second. Chunk long strings and queue them. Whisper only people known to be online, or you get "No player named X is currently playing" spam.
- **Edit boxes double `|`.** Use `^` and `:` as separators in export strings.
- **SavedVariables are written on logout and `/reload`.** A brand-new .lua file needs a full game restart, not a reload.
- **Renaming a SavedVariables table:** list both names in the toc (`SterlingQuestDB, SterlingDB`), copy the old table over once in ADDON_LOADED, then set the old one to nil. The file name follows the folder, so keep the folder name.
- **Transport detection:** `UnitOnTaxi` for flights. For boats/zeppelins, watch for a continent change (`C_Map.GetWorldPosFromMapPos` returns the continent). Ignore all position jumps while `UnitIsDeadOrGhost`.

## Testing without the game

- A stub WoW API (frames, textures, timers, events) loaded into lupa, then the addon files run against it. It catches load errors, nil calls, wrong argument shapes and logic bugs.
- Two lupa runtimes wired together simulate two players syncing, including reloads and dropped messages.
- **The suite lives in `qa/`** (geometry stub, multi-player simulator, layout audit; `all.sh` runs it all). Run the layout audit after any UI change: it catches overlaps, text under buttons and things off the edge without a screenshot.
- Older scenario files in `qa/old-scenarios/`: smoke.lua and smoke_navy.lua (every button, hover, wheel, log style, preset and slash command in both skins), look.lua (live skin switch), appear.lua (colour picker and Custom look), place.lua (side window placement), cu.lua / cupath.lua (catch-up), npc.lua (tooltips), sect.lua, sess.lua, me.lua / me2.lua (self detection), stranger.lua.
- It does not catch: missing textures, layering, exact font widths. Those need a look in game. (Layout overlap is now measured, with estimated text widths.)

## Data that can be mined

- **Questie** saves a per-character `journey` in `SavedVariables\Questie.lua` (QuestieConfig.char["Kaelith Emberfall"].journey): every quest Accept / Complete / Abandon and level-up, with timestamps. Quest names are not in it; Sterling's own name cache (`SterlingQuestDB.names`) has them.
- Questie's quest/NPC database is a compiled binary blob in the same file (questBin/npcBin), not easy to read. Read it at runtime through `QuestieLoader:ImportModule("QuestieDB")` instead.

## Sterling Quest Sync: how it works, version by version

Records a play session (positions, quests, flights, boats, hearths, dungeons, levels, deaths, notes), exports it as a string, and lets a friend follow it with a TomTom arrow, a Path checklist, its own map window with playback and a timeline, plus quest-log sync and compare between any number of partners, a Catch-up planner, and partner quest status on tooltips and in the quest log.

- Folder `Sterling`. Load order: Libs (LibStub, ChatThrottleLib, LibDeflate), Core.lua (data, sync, offline sync, path engine, slash), Theme.lua (skin, fonts, tabs), Record.lua (recorder, sessions, encode/decode), Map.lua (world map overlay, minimap trail), Reveal.lua (unexplored map data), Viewer.lua (map window + timeline + session compare), UI.lua (windows, tabs, Options, menus), Status.lua (partner quest status on tooltips and quest log), Catchup.lua (Catch-up planner), Guide.lua (welcome, tour, tips, Help), Bindings.xml, Media.
- **Names (0.3.13):** everything visible says "Sterling Quest Sync" (window, AddOns list, minimap tooltip, keybind header, help, chat prefix). The desktop app is "Sterling Quest Sync Companion" and its small add-on "the Companion add-on". Code names below are unchanged.
- **Names (5.30):** everything visible says "Sterling Quest Tracker". Code names are `SterlingQuest`: saved data `SterlingQuestDB` (migrated from `SterlingDB`), frames `SterlingQuest*`, keybinds `STERLINGQUEST_*`, slash list `STERLINGQUEST`, addon message prefix `SterlingQuest`. Slash commands stay `/stq`, `/sterling`, `/st`.
- Sync protocol number lives in `S.VERSION` (now 6). Bump it on any change to the sync message format so mismatched copies refuse each other. The addon version (`S.ADDON_VER`, from the toc) travels in `AVER`.
- Sessions: right-click for Follow, Map, Export, Send, Rename, Merge, Compare, Delete. Delete asks first and goes to a trash of the last 5; a Restore button on the Sessions page brings the latest back.
- **Partner quest status (5.32, Status.lua):** under each quest title Questie adds to a mob/object/item tooltip, a line per state (nothing if no partner started it). In the quest log, a block under the quest title. Data comes from synced snaps (`S.snaps[name].log` / `.completed`). Tooltips: titles matched by name (Questie's "[37]" prefix stripped), tagged so they're never added twice; hooks `GameTooltip:Show` and TooltipDataProcessor post-calls.
- **Map pin tooltips (5.33):** Questie's world map and minimap pins render into GameTooltip (`MapIconTooltip.lua`, rows via `TooltipLayout`), with each quest title led by a texture: its blank spacer `|TInterface\Minimap\UI-bonusobjectiveblob-inside.blp:1:<w>|t` or the reputation icon. The title matcher strips `|T..|t` and `|A..|a`; the status line reuses the spacers.
- Questie's source is on the PC (`AddOns\Questie`); stage files from it to check formats instead of guessing.
- **Nicknames and partner info (5.35):** right-click a partner in the Sync list for Set nickname / Clear nickname / Compare / Remove. `SterlingQuestDB.nicknames[charName]`; `S.PartnerLabel(name)` = your nickname, else their chosen profile name, else character first name.
- **Partner status only covers the Sync list (5.34):** never yourself; saved snapshots of anyone not in the Sync list are dropped at login.
- **Bug fixed in 5.35:** 5.32's `S.PartnerStatus(qid)` in Status.lua overwrote Core's `S.PartnerStatus(name)` (online check). Quest status is now `S.QuestPartnerStatus`. Lesson: grep for an `S.` name before defining it in a new file.
- Character names on Forever can have spaces ("Kaelith Emberfall", "Brannoc Ashvale").
- **Sync fix (5.36):** a direct request (REQ or SINCE) always gets an answer straight back to the asker: the full log, a replay plus any changes since, `CUR` (nothing new) or `OFF` (they have you unchecked).
- **Sync status in chat (5.36):** `S.SyncWith(name or nil, "quick"|"send"|"receive"|"full")`. Chat shows "Sync started" and "Sync complete", "switched off on their side", or after the timeout "didn't finish" with what's missing.
- **Lost message parts (5.37):** the queue sends 2 per second and puts back any message the game refuses; the sender keeps what it sent for 5 minutes (`outbox`); the receiver asks for missing parts with `NEED\t<kind>\t<id>\t<list>`. Full sync timeout is 60s.
- **Quest log panel moves (5.38):** the quest details panel (`QuestInfoTitleHeader`) gets re-parented between the quest log and the world map's quest panel. Keep one status block per parent and hide the others.
- **Auto record and resume (5.39):** Options > Recording. `autoRecord` (off), `autoResume` (on), `resumeWithin` (default 3 h). A game crash only keeps what was saved at the last /reload or logout.
- **Refresh button (5.40)** on the Sync tab's status card: `S.RefreshPartners()`.
- **Sync clarity (5.41):** full sync sends REQ first, then our copy. Watches CHAT_MSG_SYSTEM offline errors to stop a waiting sync.
- Resolved Nov 13: with both on 5.42, a full sync with Bran completed. The fixes that mattered: direct replies to requests (5.36), resending lost parts (5.37), asking first in a full sync (5.41).
- Partner snapshots carry only IDs for completed quests. Since 5.44, Status.lua looks up names for those IDs (Questie DB first, then the game).
- **5.45 revamp:** status lines are one line per state (Done / Ready / In log / Not started). Only partners with the eye on (`p.show ~= false`) are shown. Chat detail per area `opts.chat_<area>` 0..3 via `S.ChatLevel` / `S.Say(area, level, text)`. Auto sync (`autoSync`). Catch-up tab via Questie DB. Group hints and quest sharing (`ASK\t<qid>\t<title>`).
- **WoW skin (5.46, Theme.lua):** `S.WowSkin()` reads `opts.skin` ("wow" default, "navy"); `S.ThemeInit()` runs from ADDON_LOADED. `S.SkinWindow(f)`: dark floor, tiled `UI-Background-Rock`, `NineSlicePanelTemplate` with `ButtonFrameTemplateNoPortrait`, title tile. `S.SkinBox(f)`: tooltip box in warm grey with a toned edge. `S.Inset`, `S.BlizzTab`, `S.SectionBar`, `S.Accent()`, `S.LabelColor()`. Every Blizzard piece is pcall'd with `S.TexOK`.
- **5.47 / 5.48:** title row on its own child frame (`f.head`, level +4); close button and Options on `f.top` (+8) with an explicit OnClick. Off-white body text via `SterlingFontSmall` / `SterlingFont` (`S.FONT_SMALL`, `S.FONT`, `S.TR/TG/TB`).
- **5.49 to 5.82 (Nov 13):**
  - **Main window tabs:** Catch-up (opens by default), Path, Sessions, Sync. Options button in the title bar.
  - **Tabs:** `S.LayoutTabs` places them by absolute position (inset 9, PAD 4, GAP 2) and re-applies on show. Every tab keeps the deselected art; the selected one gets a gold wash plus a top line, with labels pinned in place (`S.tabTextPt`).
  - **Options window (480x560):** tabs General, Sync, Quest status, Recording. Look dropdown plus Apply (`S.UI_ApplyLook()`) rebuilds every window with no /reload. Window size and opacity sliders (`opts.alpha`). Chat detail dropdowns.
  - **Sync tab:**
    - "You" row (face, name, `S.MyName()`, level, version, race) with Edit, which opens `S.UI_Profile()`.
    - Partner rows: eye, face, name, status word (Online / Offline / Can't tell), "synced Xm ago" (red after a day). The sync on/off toggle lives in the right-click menu.
    - "This session" stats, Sync all.
  - **Group sync (`groupSync`, on):** off = only people on the Sync list. Strangers get a one-time chat note telling them to add each other.
  - **Self detection:**
    - `S.MyNames()` / `S.IsMe()` squash spaces and punctuation, plus `SterlingQuestDB.myFullName`.
    - A session token: `SendProfile` also sends `ME\t<token>`. The group echoes it back, which teaches us our full name and removes the bogus partner.
  - **Catch-up tab:**
    - "Catch up to" partner dropdown and a zone search (selection persists).
    - Columns Quest | Details | Lvl. Chains collapse to "then A > B". Locked quests show "Prerequisite: X (zone)".
  - **Quest log status (Status.lua):** `logStyle` default "tooltip" (Tooltip bar). Also "section" (Party progress heading that takes `QuestInfoDescriptionHeader`'s place), plain, and the older bar / thick / thin / ink (kept on purpose). NPC quest window supported.
  - **NPC tooltips:** quest givers and turn-ins use Questie's NPC questStarts / questEnds. Map pins put status under Questie's progress lines. Mobs only with `tipMobs`.
  - **Path tab:** Clear asks first (`S.UI_Confirm`). Every tab update is wrapped in `S.Safe`.
- **5.83:**
  - **Rule preset:** "Clear with a gold side line": no background, a 3px amber line down the left (it never drew before because of the comment bug).
  - **Appearance editor (Options > Quest status > Quest log appearance):**
    - Preset dropdown (6 looks + Custom).
    - Live preview on parchment (`S.StatusSample(parent)`, drawn by the same `applyStyle`).
    - Swatches for Background, Edge, Side line, Done, Ready, In log, Not started.
    - Checks for Box, Side line, Dark text. Reset to preset.
  - **Custom look storage:** `opts.tipCustom` (`bg`, `edge`, `ruleColor` as r,g,b,a; `text` as hex; `box`, `rule`, `dark`, `base`). The first edit copies the showing preset (`S.TipCustom()`).
- **6.0 (Nov 13, released on GitHub, tested in game by the author):**
  - **Older-version marking:** a partner on an older Sterling shows "v5.42 (older)" in red on their row, and the hover card says to update in WowUp. A newer one shows amber "(newer)". `S.CompareVer(a, b)` compares part by part (5.42 < 5.83 < 6.0).
  - **Window layering:** every `Window()` is `SetToplevel(true)` and calls `Raise()` on show and mouse down.
  - **HookScript on windows:** Options, Compare, Profile and Everyone used `SetScript("OnShow")`, which wiped the placement hook. Now `HookScript`.
  - **Side window placement (`S.PlaceSide(w)`):**
    - Runs when a side window or the main window opens.
    - A spot you dragged a window to is always kept.
    - Otherwise it opens left of the main window, then right, then 60px lower on either side, staying on screen and clear of other open Sterling windows.
  - **Options tabs:** selecting a tab goes through the page (`p`), but the layout lives on the window. So `p.sterlingApplyTabs` calls the window's, and `S.BlizzSelectTab` re-applies again one frame later.
  - **Reset to preset:** only acts when the look is Custom.
  - **Sample names:** both previews say Bran.
- **6.01 to 6.13 (Nov 13, released as 6.13):**
  - **Pop-ups:** the shared confirm/prompt box (`save`) opens centred over `S.activeWin` (the Sterling window last opened or clicked, set in the Raise hook), with its buttons centred along the bottom.
  - **Flat look (was Navy):** Look dropdown says "Flat (your colours)". `S.Navy(r,g,b)` / `S.NavyWith(panel, r,g,b)` re-colour every navy shade from `opts.navyColor`, keeping its brightness (reds left alone); `opts.navyAccent` replaces the blue accent. `S.FLAT_PRESETS`: 6 matching + 6 contrast pairs, shown as tiles drawn in their own colours, plus Panel / Accent swatches (`S.PickColor`), a live mini-window preview, Apply and Reset. The section sits at the bottom of Options > General and only shows while Look is Flat (`S.UI_FlatShown`).
  - **Tabs (measured in game, Nov 13):** a PanelTabButtonTemplate tab's visible art starts at its button's left edge and stops about 4 short of its right edge (art pieces hang 3 / 7 past the button, with see-through edges). Layout: whole-pixel widths, `vw = floor((W - 18 - 2*(n-1)) / n)`, even space at both ends, button width `vw + 4`, y offset +4 under the window. Set by eye with the author; don't re-derive.
  - **Selected tab glow:** our own texture (`S.FitTabGlow`), anchored to the tab's Left/Right art at (4, -6) and (-8, 5). Don't use the game's hover glow: `PanelTemplates_TabResize` re-sizes it on every layout. Lesson: when lining things up by eye, give the author a live nudge command and bake in his numbers instead of guessing from screenshots.
  - **Fix:** after Apply rebuilds the windows, `S.UI_Update` could fill a tab before it was built (the Sessions "'rest' (a nil value)" error). Unbuilt tabs are built first now.
  - **Fix:** `Window()` sets `_G[name] = f` and adds the name to `UISpecialFrames` once, so Escape finds the rebuilt windows.
  - Catch-up's bottom buttons start at the same spot with the same 4px gaps as Path and Sessions. The Partners line on the Sync tab stops before + Add.
- **6.14 to 6.16 (Nov 13, released as 6.16):**
  - Sync all sits on the same baseline as the other tabs' bottom buttons (`BOTTOM`, y 0).
  - Catch-up zone names: areas with no world map (dungeons, quest categories) used to show "Zone 2100". `areaName(areaId)` in Catchup.lua tries Questie's `l10n.zoneLookup[continent][areaId]` (continent 9 = dungeons, so " (dungeon)" is added), then `C_Map.GetAreaInfo`, then `l10n.questCategoryLookup` for negative ids ("Hunter quests"). Prerequisite zones use it too.
  - Questie stays an optional dependency (`## OptionalDeps`), decided Nov 13: most of Sterling works without it.
- **6.17 to 6.19 (Nov 13, released as 6.19): partners, invites, safer syncing.**
  - **Manual-only partners (decided Nov 13):** `groupSync` defaults to off. The stranger gate in `onAddonMessage` is `not S.FindPartner(short) and not (groupSync() and inGroup(short))`; before 6.17, group sync on let any whisper through.
  - **Discovery (Core.lua, before `onAddonMessage`):** `HELLO\t<ver>\t<CLASS>\t<level>` goes to PARTY/RAID when someone new joins (`S.GroupHello`, once per name per session), to GUILD at login and every 15 min (`findGuild`), and whispered to online friends at login (max 50). Anyone receiving it answers `HI` (same fields) by whisper after 0 to 3s, at most once per 5 min per person, only with `discoverable` on. Results live in `S.found[name] = { ver, class, level, src }` (src party > guild > friend > other); `S.FoundList()`, `S.FoundNewCount()`, `S.DiscoverNow()` (30s cooldown).
  - **Invites:** `S.Invite(name)` whispers `INV\t<6-digit code>` and remembers it in `S.invites[name]`. The receiver gets `S.UI_InvitePrompt` (Accept / Not now); Accept calls `S.AcceptInvite` (adds them, answers `INVOK\t<code>`, full sync); Not now answers `INVNO` and stays quiet for the session. The inviter only accepts `INVOK` with the matching code, from that person, within 300s. An `INV` from someone already on your list is answered automatically.
  - **Chat lines:** "X in your party has Sterling. [Add X]" (`partyNote`), using a `|Hgarrmission:sterling:invite:<name>|h` link caught by `hooksecurefunc("SetItemRef")` (WeakAuras uses the same trick; not yet clicked in game, `/st invite Name` is the fallback). "X is online (Sterling vY)" for partners (`loginNote`), never in the first 30s after login and once per 10 min per person.
  - **Hardening:** `S.IsBlocked` / `S.Block` (`SterlingQuestDB.blocked`, the x in the Add window, cleared from Options > Sync > Hidden players) and `S.Flooding` (per sender per 10s: 300 messages for partners, 15 for anyone else, then muted for the session) run before anything else. Chunked parts must have 1 <= i <= n <= 400, at most 6 unfinished copies per sender. PROF names lose `|` and tabs and are cut to 24 characters; AVER must be digits and dots; ASK titles lose `|`.
  - **UI:** "+ Add" shows a gold count of found people and opens `S.UI_AddPartner()` (name box that adds and invites, Look now, up to 11 rows grouped by source with Invite / Sent / Added and x). The invite prompt is `SterlingQuestInvite` (DIALOG strata, kept out of side placement). Options > Sync > "Finding other Sterling users": `discoverable`, `findGuild`, `partyNote`, `loginNote`, Hidden players + Clear. Slash: `/st add`, `/st invite Name`.
  - **Sync progress:** `S.sync.prog = { who, dir, got, n, t }`, set as parts go out (`rawSend`) or come in (chunk intake) for copies over 2 parts. The Sync tab's Last line reads "Receiving Bran's log 60% (12 of 20)" with a 3px green bar while it's under 6s old.
  - Tests: `test/disco.lua` (found, badge, forged / wrong-code / wrong-sender accepts rejected, real accept, prompt, block, flood, name cleaning) and `test/stranger2.lua`.
- **6.20 to 6.29 (Nov 13, released as 6.29): catch-up path order and the Path tab.**
  - **Finished quests travel in the order they were done.** `S.CompletedRank()` reads Questie's journey (`Questie.db.char.journey`, entries `{ Event = "Quest", SubType = "Complete", Quest = id, Timestamp }`, oldest first) into qid -> position; `orderDone()` sorts the done list that way in `MakeSnapshot` and in deltas (anything Questie never saw goes first, by id). A full copy ends with an extra field `^o` (field 11) meaning "this list is in order"; older copies ignore it. `ParseSnapshot` keeps `snap.rank` / `snap.rankMax` / `snap.ordered`, deltas append to `rank`, `SnapshotToString` writes them back in order. No sync protocol bump.
  - **Catch-up order** (`opts.catchupOrder`, dropdown at the bottom right of the Catch-up tab, `S.CatchupOrder()`): "route" (default) = greedy nearest-next-stop from the player's position with rules (pick up before do before turn in; a locked quest's pick-up only after its prerequisite's turn-in); "theirs" = sorted by the partner's `rank`, pick-ups at the same giver grabbed together, prerequisites first. "theirs" falls back to route with a chat line when the partner's copy isn't ordered.
  - **DO steps:** `objectiveData(qid)` uses `QuestieDB.GetQuest(qid).ObjectiveData` (+ `SpecialObjectives`), falling back to the raw `objectives` (1 monsters, 2 objects, 3 items, 4 reputation, 5 kill credit, 6 spells), `triggerEnd` and `requiredSourceItems`. Waypoint = centroid of up to 40 spawns of the first objective with spawns (items via `QueryItemSingle(id, "npcDrops"/"objectDrops")`, events via their coordinates), preferring this zone's map. The step shows the objective text. Riverglades and other Forever zones often have no objective data in Questie, so a quest turned in to the same NPC that gave it gets a DO step anyway (no location).
  - **Joined step:** a pick-up immediately followed by the same quest's turn-in becomes kind `deliver`: two pills PICK UP > TURN IN (the author picked this over "PICKTURN" / "DELIVER"), npc text "Giver >> Turn-in", done when turned in, waypoint on the giver until the quest is in your log, then on the turn-in NPC (`S.Recalc` re-points it when that changes).
  - **Path tab:** the card shows the step and /way on line 1 (click /way to place the arrow), zone and NPC plus Done on line 2. Bottom row: Auto arrow checkbox (same setting as `arrowopt`), Undo (greyed only when there's nothing to undo), Clear, then Less / Map / Import (narrower buttons so the row fits). The "earlier / more" line is gone; the step list fills the window (`pathRowsFit`: as many 18px rows as fit, spread up to 21px apart).
  - **6.23 crash (fixed in 6.24):** the card's quest name was anchored to the Undo button before Undo existed; the game aborted building the main window, so every tab was blank. The test stub now errors on `SetPoint` with a nil anchor and chains `HookScript` like the game, so this is caught.
  - Tests: `test/order.lua` (both orders, joined steps, order round trip, fallback, journey ordering).
- **0.2.30 (Nov 14, released on GitHub): the polish build before going public.**
  - **Version scheme (0.2.30):** visible version is `0.minor.patch`. Every older/newer check uses a build number worked out from the version text by `S.BuildOf`: `0.2.30` = 230, `6.29` = 229, `5.84` = 184, `1.0.0` = 10000. The toc carries the same number as `## X-Build` (`S.BUILD`). `S.CompareVer` compares builds. Bran and Tovak reinstall once (WowUp: right-click > Reinstall), because 0.2.30 sorts below 6.29 for WowUp.
  - **Two-level version notice:** `S.VersionState(name)` returns `nosync` (sync protocol differs: red "Can't sync: update needed"), `older` (amber "Outdated (v6.29)", still syncs), `newer` (amber, you're the old one) or `same`. Shown on the partner row, the hover card and the strip above the window (red for nosync, amber only when you are the outdated one).
  - **Libs (new folder `Libs`):** LibStub, ChatThrottleLib v32 (copied from Questie), LibDeflate 1.0.2 (copied from Details). Listed first in the toc. Check for newer copies once per release.
  - **ChatThrottleLib:** every addon message goes through `viaCTL` (ALERT for control messages, NORMAL for log parts). The old 2-per-second queue is only a fallback. CTL refuses messages over 255 bytes, so `CHUNK` is 232 (was 240: header plus part was 257 to 260). The game's xpcall passes extra arguments; plain Lua 5.1 doesn't, so the test stub has to emulate it.
  - **Partner limit:** `S.MAX_PARTNERS = 10`, enforced in `S.AddPartner` (returns nil and says so). An invite accepted with a full list answers "not now".
  - **Offline sync (Core.lua, window in UI.lua `S.UI_Offline`):**
    - String: `STO1:<part>/<parts>:<id>:<data>`, data = EncodeForPrint(Deflate(signature, checksum, header, body)), parts of 1880 characters for Discord.
    - Header `O1^protocol^from^to^F|D^ack^key half^version`. Body is the same text as a live SNAP (F) or DELT (D).
    - D is changes since the last copy the partner confirmed (`SterlingQuestDB.offline[name].base`, set by a live ACK or by the `ack` field in their string). No confirmed copy or no shared key means a full copy.
    - Keys: each partner entry has `k1` (my half) and `k2` (theirs). Swapped by whisper with `KEY\t<half>` at the next live sync, once per session, or carried once in an unsigned full string (trust on first use; the receiver is asked to confirm). `S.KeyState(name)` is `signed` or `half`. Nobody is removed for lacking a key.
    - `S.OfflineExport`, `S.OfflineCollect` (parts in any order, junk around them), `S.OfflineRead` (checksum catches damage), `S.OfflineCheck` (ok / confirm / refuse), `S.OfflineApply`.
    - Live and offline share `S.ApplyFull` and `S.ApplyDelta`.
    - Lesson: a missing checksum let a truncated string import half a quest history. Every string now carries one, signed or not.
  - **Session packing (Record.lua):** sessions older than 30 days have `events` and `trail` serialized (`S.Serialize`), deflated and stored in `sess.pk`; counts kept in `sess.sum`. A metatable unpacks on first read. `S.PackFlush` at logout drops the tables again if nothing changed. One session per 5 seconds, from 30 seconds after login, never in combat. Options > Recording > Old sessions switches it off (unpacks everything). The packed copy is verified by unpacking before the tables are let go.
  - **Removed:** the embedded recovered session string (10 KB of the author's own play data), `/st tabs`, `/st mapinfo`, `/st raceinfo`, the Debugging section in Options (its two buttons moved to Help > Troubleshooting).
  - **Guide.lua (new file):** welcome page once per account, 3-step tour with a gold spotlight, one-time tab tips, Help window (9 sections, same size as Options). State is account-wide in `SterlingQuestAccountDB` (`## SavedVariables`): `welcomed`, `tour`, `hints`, `told`. `/st help`, `/st tour`, `/st welcome`, `/st offline Name`.
  - **Works with:** `S.WORKS_WITH`, `S.HasAddon`. One chat line per missing addon, once per account. Block in Options > General and on the welcome page. Catch-up shows "Catch-up needs Questie".
  - **Colour-blind mode:** `opts.cb`, `S.Mark("good"|"bad"|"warn")` gives a ready-check icon (text fallback) in front of labels; quest status lines always keep their labels.
  - **Reset all settings:** `S.ResetSettings()` clears options and window positions, keeps partners, data and sessions.
  - **Combat:** pop-ups (invite, welcome, tips, tour) wait for `PLAYER_REGEN_ENABLED` (`S.AfterCombat`); the Catch-up list rebuilds at most every 3 seconds in a fight; the tooltip hook is wrapped so an error can't leave it switched off.
  - **Layout rules (found by measuring every window):**
    - Windows with a sunken panel (main, Options, Compare, Profile, Help, Welcome): content 12 from the sides, 38 from the top, 12 from the bottom.
    - Small dialogs and tool windows: 14 from the sides, buttons 10 from the bottom; pop-up buttons are a centred pair.
    - Bottom button rows: 21 high, 4 apart, on the same baseline in every tab.
    - Any text beside a button gets a right anchor and `SetWordWrap(false)`, so a wider font truncates instead of overlapping.
    - Don't give a region two centre anchors that disagree (LEFT to one frame and RIGHT to another at a different height). Use a TOP anchor plus RIGHT.
    - Every Sterling window follows Window size and opacity (set in `Window()`).
    - Title bar: title left; version, Help and Options right-aligned; a long title is cut short.
    - Options: every control and label starts 4 in; section titles sit 8 inside their bar.
    - With more than 6 partners the "N more" line sits under the list (it used to land on + Add). The Everyone window widens and narrows its columns up to 10 partners.
  - **Test harness (in `qa/`):** `wow.lua` is a stub with real geometry (anchors, scale, visibility, scroll children); `sim.py` loads the addon from its toc with the real libraries and wires any number of players together; `audit.lua` reports overlaps, things outside the window, text cut off, tight buttons and ambiguous anchors; `render.py` draws rough previews. `all.sh` runs everything: sync, offline, packing, ten partners, guide, smoke, 6.29 interop, layout at normal and 25% wider fonts in both looks, the 19 older scenario files, and a lint.
- **0.2.31 (Nov 14, released): stops the repeated full syncs.** the author's Sync tab showed 8 full copies out in one session; a simulated idle hour gave 15 full copies and 367 messages (now 1 and 66). `qa/t_resync.py` covers it.
  - Cause 1: `FRIENDLIST_UPDATE` / `GUILD_ROSTER_UPDATE` with the list momentarily empty counted as "went offline", which called `S.ResetSync` and cleared `pinged`, so the next contact sent the whole log again. Now the sync state is kept (the receiver's SINCE sorts out anything missed) and a partner only counts as "came online" after 3 minutes of looking offline (`S.offSince`).
  - Cause 2: at login both sides sent REQ at once and each answered every REQ with a full copy. Now a REQ is not answered with a second full copy while one sent under 20 seconds ago is still unconfirmed (`st.fullAt`, `st.acked`). A REQ after the confirmation is deliberate and gets a fresh copy.
  - Profile, version and the self token go to each partner at most every 30 minutes (`S.profAt`), not with every answer.
  - Lesson: never treat one empty friends-list or roster read as offline.
- **0.2.32 (Nov 14, released): Catch-up opens on your zone.** Opening the tab (or the window) picks the zone you're standing in instead of the first one alphabetically.
  - `S.CatchupHere(zones)` (Catchup.lua): matches `C_Map.GetBestMapForUnit` against each zone's map, walks up `parentMapID` (caves, mines, city floors) until a continent, then falls back to the zone name (`GetRealZoneText` / `GetZoneText`).
  - `page.follow` is set on the tab's OnShow and by `S.UI_ZoneChanged` (from `ZONE_CHANGED_NEW_AREA`, 1s later, skipped on a flight path). `page.manual` (a click, a typed search, Enter) stops the following until you leave the tab.
  - No catch-up where you stand: keeps the last pick, else the first zone. `qa/t_zone.py` covers it.
- **0.2.33 (Nov 14, released): Catch-up only lists quests the partner turned in.** the author's Stranglethorn path to Bran (Brannoc Ashvale) had Zanzil's Secret, Split Bone Necklace, Venture Company Mining and later chain parts that Bran only had in his log. `S.CatchupZones` used to add the partner's log quests too; now only with `opts.catchupLog` (Options > Sync > "Catch-up: include quests they only picked up", off). The option is part of the zone cache stamp. Lesson: check the partner's saved snapshot (`SterlingQuestDB.snaps`, fields 4 = log, 5 = done) before guessing.
- **0.2.34 (Nov 14, released): steps finished out of order show as done.** The Path list only marked rows before the current step as done, so a DO step further down (Tiger Mastery, finished early) still looked open. Rows after the current step now ask `S.StepSatisfied` for quest kinds (`QUEST_KINDS`: pickup, turnin, deliver, do, objective); travel and note steps still wait their turn. `S.ReadLog` also takes `info.isComplete` from `C_QuestLog.GetInfo`. `qa/t_ahead.py` covers it.
- **0.2.35 (Nov 14, released): no repeated "is online" lines.** Bran saw "the author is online" about every 20 minutes. The roster/friends list sometimes doesn't contain the partner at all (`S.PartnerStatus` returns `false, nil`), which counted as offline; after 3 minutes `pinged` was cleared and the next sighting printed the line. With 0.2.31's lower traffic, `heard` (under 2 minutes counts as online) went stale more often. Now a nil source is "can't tell" and is ignored, and nobody counts as offline within 10 minutes of their last message (`S.LastHeard`). `S.PartnerLoginNote` also needs Sync chat detail Simple or more (Quiet = failures only). `qa/t_online.py` covers it; it fails on 0.2.34.
- **0.2.36 and 0.2.37 (Nov 15, released as 0.2.37): new partners linked only one way.** Tovak (Tovak Stoneroot) invited the author; he clicked Accept more than 5 minutes later. The inviter only honoured `INVOK` within 300s (and `S.invites` was lost on reload), so Tovak never added the author; his full sync then hit her stranger gate and the flood guard muted him ("Ignoring Kaelith Emberfall"). After her reload the same happened again.
  - Invites live in `SterlingQuestDB.invites` for a day (`S.Invites()`, `S.PendingInvite`, `S.INVITE_TTL`); any matching code from that person is accepted.
  - The flood guard counts only messages from listed people and discovery messages (HELLO/HI/INV/INVOK/INVNO) from anyone; other stranger traffic is dropped without counting. Pending invitees get the partner cap (300).
  - A stranger's REQ/SINCE/SNAP/DELT is answered with `NOTP` (once a minute); the sender's pending sync ends with "X hasn't added you yet. Ask them to type your name in + Add" (`S.SyncHeard(name, "notp")`).
  - Guild HELLO (every 15 min) only prints the "is online" line when nothing was heard from them for 20 minutes; HELLO from a partner now updates `heard` (`S.MarkHeard`).
  - Fixing a one-way link by hand: the side missing the other adds them with + Add; the side that has them answers the invite automatically.
  - `qa/t_newpartner.py` covers: normal add, accept 8 minutes late with the invite surviving, one-way link after reload. The late case fails on 0.2.35.
  - Offered, not built: 0.2.38 auto re-invite when `NOTP` arrives from a listed partner (amber "Not linked" row, one invite per session). Decided earlier: partners are never removed automatically.
- **0.2.38 (Nov 15, released): Sterling Quest Sync app support** (handoff doc "Sterling Quest Sync - Handoff to Quest Tracker", step 5; contract in "Sterling Quest Sync Plan" > File formats v1). Not tested in game yet.
  - `nextSeq()` = max(counter + 1, `GetServerTime()`), so one character on two PCs keeps rising copy numbers. `qa/t_twopc.py` (fails on 0.2.37).
  - Character ids: `S.MyGUID()`, `S.ValidGUID`, `S.PartnerByGUID`. Sent as a separate `GID\t<guid>` message beside PROF (PROF's last field takes the rest of the line, so an extra field would have leaked into older copies' names). Stored as `p.guid`.
  - Removing a partner with a GUID records `SterlingQuestDB.removedG[guid] = GetServerTime()` (kept 90 days); new partners get `p.change = GetServerTime()`.
  - Outbox (`S.AppOutbox`, at PLAYER_LOGOUT before packing): `SterlingQuestSyncOut.characters[guid] = { name, realm, saved, proto, self, partners, applied }`. Partner packets are a one-part full offline string's data (`S.AppPacket`), signed with the app pair key (sorted my_key..partner_key) or the game key `sharedKey(p)`. Self packet (`S.AppSelfPacket`): `S1` + serialized `{ done = qid -> finish time, nick = nicknames }`.
  - Inbox (`S.AppInbox`, 2s after the first PLAYER_ENTERING_WORLD): pairs into `SterlingQuestDB.appPairs`; packets sorted by seq, only above `SterlingQuestDB.appApplied[from]`; partner packets must be full, our protocol, addressed to us, and signed by the pair key or game key. A pairing made in the app adds the partner in game unless we removed them after that pairing. Ended pairing or key mismatch = `S.app.problems[guid] = "resync"` ("missing key, resync" on the row and hover). Self packets merge into `SterlingQuestDB.otherDone`; `S.CompletedRank` now orders by finish time (Questie journey `Timestamp`) across both PCs.
  - Version notices from `app.latest` / `app.sterling_latest`, once per session in chat; Sync tab "App" line (checked time, then missing key / update / got X / up to date), only when the companion is installed. Options > Sync > "Sterling Quest Sync app" with a copyable link (`S.UI_LinkBox`, `S.APP_LINK`); Help > Offline sync mentions it. Auto-sync note shortened to one line to make room.
  - `## OptionalDeps` adds `SterlingQuestSync`. New S medallion `Media\icon.tga` (from `SterlingIcons\quest`; full restart to see it). `glyph.tga` unchanged.
  - `qa/t_app.py` (29 checks) plays the app: validates the outbox against the app's rules (data only, GUID/name/packet patterns, sizes, no k1/k2), writes inboxes, covers game-key and pair-key packets, replays and older numbers, wrong keys, ended pairs, app-made pairing, removal marks, self merge, broken inboxes, no companion.
- **0.2.39 (Nov 15, released): auto-pairing** (handoff section 9). Sterling carries the app's one-time pairing code between two Sterling partners; it never makes, changes or shows one.
  - Inbox `offers` -> `S.app.offers[guid] = { code, expires }` (code must match `S.CODE_PAT`, the app's `[A-HJKMNP-TV-Z2-9]{4}-...` shape; expired offers dropped).
  - `S.AppSendCodes` (after the inbox read and every 30s): to a partner who is on, online, has a known GUID and a game key, whisper `PCODE\t<code>\t<sig>` (sig = `sign(sharedKey, "PCODE\n"..code.."\n"..fromGUID.."\n"..toGUID)`). Once per code; resent every 2 minutes up to 5 times only while unacknowledged; a new code goes out at once. `SterlingQuestDB.codeSent[guid]` cleared when the offer disappears.
  - Receiver (`S.AppTakeCode`): only from a listed partner with a known GUID and a matching signature; keeps the newest per sender in `SterlingQuestDB.appCodes[guid] = { code, time = GetServerTime() }`, answers `PCOK\t<code>`. Outbox `codes[guid]` (dropped after a day, or once the inbox shows an active pair with that sender).
  - Codes are hidden everywhere: `S.HideCode` in the Sync traffic list and every debug line.
  - Outbox `partners[guid].name` = the partner's label (nickname, chosen name, else first name), checked against the app's name rule.
  - `qa/t_autopair.py` (21 checks): send once, ack, saved with server time, never in chat or traces, not resent, new code sent and replaces, cleared on active pair, held while offline then sent, bad shapes / expired / strangers' offers never sent, bad signature and stranger codes refused.
- **0.2.40 (Nov 15, released): who has the app** (handoff section 10). A 0.2.40 auto-pairing readout on the hover card was built first, then cancelled by the author (not needed); this 0.2.40 replaces it.
  - `SendProfile` sends `APPV\t<version>` beside PROF/GID: `S.MyAppVersion()` = `SterlingQuestSync_Inbox.app.version` when the companion is loaded. Empty value = no companion (no app). Companion there but no version in its inbox = no APPV at all, so nothing gets overwritten.
  - Receiver keeps it on the partner entry (`p.app` = version string or false; nil = not seen since 0.2.40 or an older Sterling). `S.AppVerOK`: two or three groups of 1 to 4 digits, anything else ignored, last good value kept.
  - Outbox `partners[guid].app` = version or false; left out when nil.
  - `S.AppSendCodes` skips partners with `p.app == false`.
  - Hover card "Sync app" line (when you have the app): paired / they have it (vX), not paired yet / they don't have it yet / not paired / missing key, resync.
  - `qa/t_hasapp.py` (16 checks).
- **0.2.41 (Nov 15, released as 0.2.42): female portraits.** Your profile window has a second row of faces (female), window 340x274. `S.SetFace(t, race, female)` tries `raceicon-<race>-female` first (Skyborne: skyborne then bloodelf), then the other sex, then the classic sheet's bottom half. `profile.female`; sent as a separate `FACE\tm|f` right after PROF (older copies ignore it, so they show the male face); kept across later PROFs. Partner rows, the You row, map markers and new sessions use it. `qa/t_face.py` (9 checks).
- **0.2.42 (Nov 15, released): outbox names corrected.** `characters[me].name` and `partners[guid].name` = full character name ("Kaelith Emberfall", from `GetUnitName("player", true)` without a realm suffix; partners from `p.name`). `nick` = only a nickname set in Sterling: for yourself the Your profile display name when it isn't just your character name or its first word; for a partner `S.Nickname`. Left out when none. The app shows `nick` on top, else the name. Checks added to `qa/t_autopair.py` (26).
- **0.2.43 (Nov 15, released): favourite partners** (handoff section 12). Star on each Sync tab row (`Media\star.tga`, own 32x32 TGA; new file, full restart), between the face and the name (name now at x 74). Also in the right-click menu. Up to `S.MAX_FAVS` = 5; a 6th says "You can favourite up to 5 partners." Needs the partner's GUID (one live sync on 0.2.38+).
  - `SterlingQuestDB.favs` (GUIDs in order) and `favsChange` (server time, bumped only on a real change). `S.Favs`, `S.IsFav`, `S.SetFav(p, on)` (false + "full" / "noid"), `S.ToggleFav`, `S.PartnersSorted()` (favourites first, used by the Sync tab). Removing a partner unstars them.
  - Outbox: `favs` always, `favs_change` when ever set. Inbox: `favs` + `favs_change` newer than ours replaces the whole list (cleaned: valid GUIDs, not our own, no repeats, max 5); missing `favs_change` = ignored.
  - Lesson: `S.Favs()` stores a fresh cleaned table each call, so grab the list after `S.FavIndex`, not before. `qa/t_favs.py` (17 checks).
- **0.2.44 (Nov 15, released as 0.2.45): star moved onto the face.** In 0.2.43 the star sat between face and name and pushed the name to x 74, so the second line ("lvl 43 · Brannoc Ashvale") got cut off. Now it's a 13px badge centred on the face's top-left corner (`r.paintStar`): gold when a favourite, otherwise shown faintly only while the row is under the mouse. Name and detail lines back at x 58. `qa/t_app.py`'s k1/k2 check now looks at table keys only (a packet's text can contain "k1" by chance).
- **0.2.45 (Nov 15, released): Sync rows tidied (the author's call).** The partner's version moved to the top line, just left of the status word (`r.ver`): grey "v0.2.44" when current, amber "Outdated v0.2.40", amber "v… (newer)", red "Update needed" when they can't sync. Second line is now just "lvl 43 · Brannoc Ashvale". The Partners header is two lines: "Partners 2/10", then the hint "Star: favourite · eye: show in tooltips · right-click: more" (header still 26 high, so the App line stays clear of the auto-sync note).
- **0.2.46 (Nov 15, released): app partner list details** (handoff section 11).
  - You (`characters[me]`): `level` (UnitLevel), `class` (token from UnitClass), `race` (UnitRace), `sterling` (`S.ADDON_VER`).
  - Partners: `level` (their quest-log copy, else last CHAR/HELLO), `class` token, `race` (UnitRace text they sent, e.g. "Night Elf"), `seen` = `GetServerTime()` of the last live SNAP or DELT applied from them (`p.seen`). Each left out when unknown or not valid; never guessed.
  - New `CHAR\t<level>\t<CLASS>\t<race>` message from `S.SendProfile` (older copies ignore it); stored as `p.lvl`, `p.class`, `p.race` for listed partners only. HELLO/HI also fill `p.class` / `p.lvl`.
  - `qa/t_details.py` (12 checks). Handoff check (Nov 15): sections 1 to 12 now done, apart from the differences listed in that reply (GID message, empty APPV, `favs_change` only once set, removing unstars, starring needs a GUID).
- **0.2.47 (Nov 15, released as 0.2.48): Partners hint fits.** The hint under "Partners 2/10" was still cut off beside + Add (estimated 348 wide in a 278 box). Now it uses the star (gold) and eye textures inline: "[star] favourite   [eye] tooltips   right-click: more". Lesson: check a no-wrap line's `GetStringWidth()` against its width in the stub; the layout audit doesn't flag deliberate truncation.
- **0.2.48 (Nov 15, released): favourite star in front of the name** (the author: easier to see than on the portrait). `r.paintStar`: a favourite gets an 11px gold star at x 58 on the name line and the name moves to x 72; anyone else keeps the faint hover badge on the face corner (click it to star them).
- **0.3.01 (Nov 15, released): version bump for WowUp's release.json** (the author picked the number). Same code as 0.2.48; build 301 (`S.BuildOf("0.3.01")` = 301). WowUp showed "We were unable to verify if the latest release of this addon is compatible with your selected client" because the release had no `release.json`. Every release now attaches one beside the zip (see "Addon Releases (WowUp)").
- **0.3.02 (Nov 15, released): security audit items.**
  - GID is no longer trusted as sent: `S.TakeGID(short, gid)` stores it only when `GetPlayerInfoByGUID(gid)` returns the sender's own name (`S.GIDMatches`, via `sameName`). Not known to the client yet = kept in `S.pendingGID[short]` (session only) and retried on their next message from the list; a different name = dropped, not retried. `qa/t_gidcheck.py` (9 checks). The sim now has a real `GetPlayerInfoByGUID` (every player's id, plus `sim.UNCACHED` for "not known yet").
  - Release zips are checked with `qa/zipcheck.py` before upload: no `.exe .dll .bat .cmd .com .scr .msi .ps1 .vbs .js .lnk .url .jar .reg`, no names ending in a dot or space, no Windows device names (CON, PRN, AUX, NUL, COM1-9, LPT1-9). Sterling's zip is only `.lua .tga .toc .xml`.
  - Not known yet: whether this client caches a partner's id from addon whispers alone. If a far-away partner's id never confirms, they'll show "needs one live sync" until the game has seen them (party, guild, nearby).
- **Released v0.3.08 (Nov 15)** to GitHub with release.json; covers 0.3.03 to 0.3.08.
- **0.3.08 (Nov 15): minimap button follows square minimaps.** `place()` in UI.lua BuildMinimap reads `GetMinimapShape()` (set by square map addons like Leatrix Plus, SexyMap, ElvUI) and uses the LibDBIcon quarter table: round quarters on the circle, square quarters slide along the edge. Radius follows the minimap size (width/2 + 10, same 80 as before on a normal map). Re-placed on Minimap OnSizeChanged and 1s after PLAYER_ENTERING_WORLD. Test: `qa/t_minimap.py`.
- **0.3.07 (Nov 15): test mode quest status.** `S.QuestPartnerStatus` is swapped for a made-up mix (done / ready / in log with progress / not started) for the 4 fake partners, worked out from the quest id so it's steady per quest but varies across quests. Shows in the quest log, NPC quest window, and mob/object/map pin tooltips. Real log titles are copied into the test copy's `names` so tooltips still find those quests. Restored on off.
- **0.3.06 (Nov 15): test mode Sync "Last" line reads "Auto sync with Bran: 3 changes"** (fake `S.sync.lastEvent`, `S.sync.prog` cleared, `S.pending` swapped for an empty table and restored on off).
- **0.3.05 (Nov 15): test mode Catch-up looks real.**
  - `S.TestQuestPicks` (Catchup.lua) scans Questie ids 1-12000. Bran gets every Horde-or-shared Stranglethorn quest, plus up to 6 (level 44 and under) in Thousand Needles, Desolace, Arathi, Dustwallow, Badlands, Swamp of Sorrows, Hillsbrad and Stonetalon.
  - Questie's IsDoable checks your real character, which caused "Already complete". In test mode `doable`/`whyNot` judge only by prerequisites against the made-up done list.
  - `S.ReadLog` is faked too (Tiger Mastery ready to turn in, Bloodscalp Ears in progress) and restored on off.
- **0.3.04 (Nov 15): test mode fills every tab.**
  - Catch-up: `S.IsFlaggedDone` and `S.ReadCompleted` are swapped for a small made-up "your done" list, so Bran's finished Stranglethorn quests show. Partners' done lists widened.
  - Sessions: 3 made-up sessions (two of yours, one of Bran's) with events and a trail.
  - Path: follows Bran's session via `S.FollowSession`.
  - `S.SetWaypoint` and `S.ClearWaypoint` do nothing in test mode, so your TomTom arrow isn't touched.
  - Off restores your real path (`S.legs`), check-offs, catch-up label and map session.
- **0.3.03 (Nov 15): hidden screenshot mode for README pictures.** `/st testmode` toggles it (no alias; not in Help or the command list).
  - `S.TestModeOn` swaps `SterlingQuestDB` for a deep copy with made-up data (4 partners: Brannoc Ashvale "Bran" fav, Mirelle Duskwhisper outdated 0.2.45, Tovak Stoneroot "Tovak" fav offline, Zil'ana Frostcall outdated 0.2.40 can't tell; quests from Stranglethorn), and swaps `S.snaps`, `S.profiles`, `S.addonVers`, `S.sync`, `S.app`, `S.PartnerStatus`, `S.MyName` ("Kaelith Emberfall", display name Kaelith, lvl 43 via `S.MyLevel`). Sessions, path and catch-up state are empty in the copy.
  - Nothing goes out (`send`, `rawSend`, `viaCTL` return early), nothing comes in (`onAddonMessage` returns), `S.AppOutbox` does nothing. Anything changed while it's on lives only in the copy.
  - Off: `/st testmode` again, or PLAYER_LOGOUT (so a /reload) restores the real tables first, before the outbox and the save. Refused while a recording is running (it would be lost).
  - Amber "TEST DATA · nothing is saved or sent" above the main window (`S.UI_TestTag`); chat "Test mode on: nothing is saved or sent".
  - `qa/t_testmode.py` (16 checks at 0.3.03, 36 by 0.3.07).
- **Catch-up reasons were blank with current Questie (contributed):** Questie 12.21 (the Forever build) changed `QuestieDB.IsDoableVerbose` to `(questId, returnText, returnBrief, withRequirements)`; older builds took `(questId, debugPrint, returnText, returnBrief)`. Sterling passed `false, true, true` (no debug, text, brief), which 12.21 reads as "no text" and answers with "", so every reason under "Not available to you" was blank ("needs a profession" and the rest).
  - `whyNot` (Catchup.lua) now passes `true, true, true`, which gets the brief text from both, and `S.PlainReason("")` says "not available to you". The stub in `qa/questie.lua` gives "" without returnText too, like 12.21. `qa/t_questiereasons.py` (8 checks) fails on 0.3.22.
- **Catch-up leaves out quests you can't take (contributed):** a druid's Start path went to warrior quests. `S.CatchupPlan` checked for a missing prerequisite before Questie's reason, so the first quest of a class chain was "other" ("wrong class") but every follow-up was "locked", and `buildStops` puts locked quests in the path.
  - `outOfReach(qid)` (Catchup.lua) runs first for any quest that isn't doable: `requiredClasses` against your class token (`CLASS_IDS`, flag 2^(id - 1)), `requiredRaces` through Questie's `QuestiePlayer.HasRequiredRace` (it knows Forever's own races; no answer = allowed), then Questie's reason: anything in `PLAIN` other than the two pre-quest reasons (class, race, profession, exclusive, event, reputation...) stays after the prerequisite is done.
  - A quest held back only by prerequisites is out of reach when its prerequisites are: one of `preQuestGroup`, or every one of `preQuestSingle` (any one will do, so a Horde/Alliance pair stays locked). Four levels deep, answers kept per plan. Such quests go to "Not available to you" with the reason ("wrong class", "needs a profession") and never into the path. Test mode skips it (it reads your real character).
  - Group share hints: `theirDoable` checks the partner's class (`p.class`, from CHAR/HELLO; unknown = allowed), so a hunter quest isn't offered to a warrior. Race isn't checked there (partners send localised race text).
  - `qa/t_classquests.py` (22 checks) fails on 0.3.22.
  - Reasons name who a quest is for: "Warrior only", "Hunter or Druid only", "Night Elf only", "Alliance only" (Questie's `raceKeys.ALL_ALLIANCE` / `ALL_HORDE`), "Blacksmithing only", "needs Blacksmithing 150". `classText` reads `requiredClasses` (`CLASS_BY_ID`, `CLASS_NAMES`), `raceText` reads `requiredRaces` against `RACE_BITS` (2^PlayableRaceBit, plain arithmetic so Forever's Skyborne bits past 32 work), `professionText` names `requiredSkill` through `QuestieProfessions:GetProfessionName`. `namedReason` does the same for Questie's own class, race and profession reasons. More than three names, or none to go by, keeps the plain reason ("wrong class"). Share hints use it too. `qa/t_reasonnames.py` (14 checks).
- Older history: 5.29 objective steps record their text; 5.30 internal rename to SterlingQuest, sync 6; 5.31 icon, right-click menu, rename and delete for any session, Restore button.
