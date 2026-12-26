-- Debug warp: swap one script load for the scene to reach. Needs emu.py --debugger (exec hook).
--   --var "SCENE='av10_003'"   AV chunk 3 of kind 10 (SCP/1/AV01_00.BIN); kind = BU*10 + NO
--   --var "SCENE='main_14'"    SCP/MAIN/S14.BIN (kind 0, id 14)
--   --var "SCENE='map_01'"     town or world map (kind 1, id 1)
-- Loads go through 0x80041D24(a0 = kind | id<<16); the current one is at 0x800CF67C. See docs/re/debug.md.
--   AT=n            swap the n-th script load after boot (default 1)
-- scene_states.py passes SCENE_FLAG/SCENE_VAL; 0x800C6A05 (free EXE space) turns 1 once the target script is current.
local LOAD, CUR, FLAG = 0x80041D24, 0x800CF67C, 0x800C6A05

local function mem() return PCSX.getMemPtr() end
local function u32(a)
  local m, o = mem(), a % 0x200000
  return m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
end

local target
if SCENE and SCENE ~= "" then
  local kind, id = SCENE:match("^av(%d%d)_(%d%d%d)$")
  if not kind then kind, id = 0, SCENE:match("^main_(%d%d)$") end
  if not id then kind, id = 1, SCENE:match("^map_(%d%d)$") end
  if not id then error("warp.lua: no scene " .. SCENE) end
  target = tonumber(kind) + tonumber(id) * 65536
end

-- The game's own New Game init ends by loading chapter 1's first chunk (kind 10, id 0): swap that one load, so the
-- target starts with a fresh game state (the presses below walk there).
local AT_SCID, warped = 10, false
L.on_exec(LOAD, function()
  local a = PCSX.getRegisters().GPR.n.a0 % 2^32
  if LOG_LOADS then
    L.log(string.format("LOAD frame %d kind %d id %d", L.frame, a % 65536, math.floor(a / 65536)))
  end
  if target and not warped and a == AT_SCID then
    warped = true
    PCSX.getRegisters().GPR.n.a0 = target
    L.log("WARP " .. SCENE .. " frame " .. L.frame)
  end
end)

-- Cold boot > title (Start) > New Game (circle) > chapter select > chapter 1: the buttons, so scene_states.py needs
-- no route. The warp fires about frame 9840; after it the script idles. WALK=0 to drive with --route instead.
if target and WALK ~= 0 then
  L.press("-", 2400)
  L.press("start", 6)
  L.press("-", 600)
  for _ = 1, 29 do
    L.press("circle", 6)
    L.press("-", 234)
  end
end

-- WALK=0 with FROM_STATE=1 (tools/debug/tour.py): the run starts from a state of the same build saved during that walk.
if target and FROM_STATE then
  L.on_frame(function(f)
    if not warped and f % 60 == 0 and L.route_done() then L.press("circle", 6) end
  end)
end

-- MENU = "600 down;60 circle;90 -" drives the scene: wait that many frames (the first count starts at the warp), save
-- the shot keyNN, press the button. Stops at the end.
-- BOOT=1 with WALK=0: no warp, the steps count from power-on (title screen, New Game).
if BOOT then target, warped = nil, true end
if (target or BOOT) and MENU then
  local steps, n, due = {}, 1, nil
  for wait, button in MENU:gmatch("(%d+) ([%w%-]+)") do steps[#steps + 1] = { tonumber(wait), button } end
  L.on_frame(function(f)
    if not warped then return end
    due = due or f + steps[1][1]
    if f < due then return end
    L.shot(string.format("key%02d", n))
    next_strings(n)
    if steps[n][2] ~= "-" then L.press(steps[n][2], 6) end
    n = n + 1
    if steps[n] then due = f + steps[n][1] else L.stop() end
  end)
end

local BASE = 0x800CF684  -- u32: where the running script lies (0xC34(gp)); its offsets count from there

-- POKE = "300 800E93C8 000102;..." writes bytes, that many frames after the warp (the example: items in the inventory).
-- An address @OFFSET lies in the running script: "900 @dd 2a01003a08" makes a map jump to its save question.
if target and POKE then
  local start
  L.on_frame(function(f)
    if not warped then return end
    start = start or f
    for wait, inside, address, bytes in POKE:gmatch("(%d+) (@?)(%x+) (%x+)") do
      if f == start + tonumber(wait) then
        local at = (tonumber(address, 16) + (inside == "@" and u32(BASE) or 0)) % 0x200000
        for h in bytes:gmatch("%x%x") do
          mem()[at] = tonumber(h, 16)
          at = at + 1
        end
      end
    end
  end)
end

-- POINTERS = { {at = {address, ...}, to = {address, ...}}, ... } (qa.py menus): one kind of program string each (skill
-- names, ...). At every step of MENU all pointer words `at` go to the next string of `to`: every text in its own box.
function next_strings(step)
  for _, kind in ipairs(POINTERS or {}) do
    local to = kind.to[(step - 1) % #kind.to + 1]
    for _, at in ipairs(kind.at) do
      local m, o = mem(), at % 0x200000
      for i = 0, 3 do m[o + i] = math.floor(to / 256 ^ i) % 256 end
    end
  end
end

-- SWAP = { {address, ...}, ... }: the same for strings the program code points at: whenever the game draws one of a
-- list, it draws the list's next one instead.
if SWAP then
  local kinds, now = {}, {}
  for n, list in ipairs(SWAP) do
    now[n] = 0
    for _, a in ipairs(list) do kinds[a] = n end
  end
  local chosen = {}  -- what stands for an address, until the next key: menus draw the same string twice or more
  local keyed = 0
  local function swap()
    local r = PCSX.getRegisters().GPR.n
    local a = r.a0 % 2^32
    local n = kinds[a]
    if not n then return end
    if L.frame - keyed > (SWAP_HOLD or 30) then chosen, keyed = {}, L.frame end
    if not chosen[a] then
      now[n] = now[n] % #SWAP[n] + 1
      chosen[a] = SWAP[n][now[n]]
      chosen[chosen[a]] = chosen[a]
    end
    r.a0 = chosen[a]
  end
  L.on_exec(0x80035B48, swap)  -- draw_string_at
  L.on_exec(0x80046AA8, swap)  -- text at a cell
end

-- MAP_POINTS = { {name, x, y, type}, ... } (qa.py maps): on a walkable map, put the hero on each point (variables 0x101 and
-- 0x102), shoot the place sign, then the question at the door.
if target and MAP_POINTS then
  local VARS, n, due, step = 0x80102E70, 0, nil, 0
  local function put(var, value)
    local at = (VARS + 4 * var) % 0x200000
    mem()[at], mem()[at + 1] = value % 256, math.floor(value / 256) % 256
  end
  L.on_frame(function(f)
    if not warped then return end
    due = due or f + (MAP_WAIT or 1300)
    -- every place becomes a plain door (kind 1): story places walk in by themselves, closed ones show no sign
    local places = mem()[0xCF5EC]
    for i = 0, places <= 40 and places - 1 or -1 do
      mem()[0xCFDD0 + 62 * i], mem()[0xCFDD1 + 62 * i] = 1, 0
    end
    if f < due then return end
    local p = MAP_POINTS[n]
    if step == 0 then  -- to the next point
      n, step = n + 1, 1
      p = MAP_POINTS[n]
      if not p then return L.stop() end
      put(0x101, p[2]); put(0x102, p[3])
      due = f + 110
    elseif step == 1 then
      L.shot(p[1])
      L.press("circle", 6)
      step, due = 2, f + 90
    elseif step == 2 and n == 1 then  -- once a map: the second answer under the highlight
      L.shot(p[1] .. "_ask")
      L.press("right", 6)
      step, due = 3, f + 40
    else
      L.shot(p[1] .. (step == 3 and "_no" or "_ask"))
      L.press("cross", 6)
      step, due = 0, f + 80
    end
  end)
end

-- MOVIE_CUES = { {name, movie frame}, ... } (qa.py movies): a shot when the movie INJECT started gets to each frame.
if target and MOVIE_CUES then
  local n, shot_at = 1, nil
  L.on_exec(0x80065CE4, function()  -- v0 = the number of the frame just read
    local cue = MOVIE_CUES[n]
    if cue and not shot_at and PCSX.getRegisters().GPR.n.v0 % 2^32 >= cue[2] then shot_at = L.frame + 12 end
  end)
  L.on_frame(function(f)
    if not shot_at or f < shot_at then return end
    if not MOVIE_CUES[n] then return L.stop() end
    L.shot(MOVIE_CUES[n][1])
    n, shot_at = n + 1, nil
    if not MOVIE_CUES[n] then shot_at = f + 10 end
  end)
end

-- String viewer (tools/debug/view.py): VIEW = { {id, hex bytes of the string up to and with 1B 00}, ... }. At the host
-- scene's next text op, the strings are written over the script as inline text ops, so the game shows each in its
-- own box; mash circle to page through them.
local FETCH = 0x800409C4  -- opcode fetch (v0 = pc)
local ops, shot_at, shot_name, page, page_from = nil, nil, nil, 1, 0
local last, reached = nil, false

local function inject(pc)
  local m, base, at = mem(), u32(BASE), pc
  ops = {}
  local function put(b) m[at % 0x200000] = b; at = at + 1 end
  for i = 1, #VIEW + 1 do  -- the last op is only an end mark: reaching it means every page was read
    ops[at] = i
    local function op(window, hex)
      local text = at + 7 - base  -- arg 1 = the text's offset from the chunk base: it follows, so no call
      for _, b in ipairs({ 0x0F, 0x05, 0x00, window, 0x00, text % 256, math.floor(text / 256) }) do put(b) end
      for h in hex:gmatch("%x%x") do put(tonumber(h, 16)) end
    end
    if VIEW[i] and VIEW[i][3] then  -- the speaker's name, in a box of VIEW[i][4] characters
      for _, b in ipairs({ 0x95, 0x00, 0x00, VIEW[i][4] }) do put(b) end
      op(4, VIEW[i][3])
    end
    op(VIEW[i] and VIEW[i].window or 1, VIEW[i] and VIEW[i][2] or "1b00")
  end
end

if VIEW and target then
  L.on_exec(FETCH, function()
    if not reached then return end
    local pc = PCSX.getRegisters().GPR.n.v0 % 2^32
    if not ops then
      if u32(CUR) == target and mem()[pc % 0x200000] == 0x0F then inject(pc) else return end
    end
    local i = ops[pc]
    if not i then return end
    if not VIEW[i] then
      L.log("VIEW done")
      L.stop()
      return
    end
    shot_at, shot_name, page, page_from = L.frame + (VIEW_WAIT or 90), VIEW[i][1], 1, L.frame
    L.log(string.format("VIEW %s frame %d", shot_name, L.frame))
  end)
end

-- INJECT = "3c 01 00 18 00 01 ..." writes script instructions over the target's next text op, once: starts a program
-- module (3C n) or any other instruction a scene reaches only with story flags.
if INJECT and target then
  local done = false
  L.on_exec(FETCH, function()
    local pc = PCSX.getRegisters().GPR.n.v0 % 0x200000
    if done or not reached or u32(CUR) ~= target or mem()[pc] ~= 0x0F then return end
    done = true
    for h in INJECT:gmatch("%x%x") do
      mem()[pc] = tonumber(h, 16)
      pc = pc + 1
    end
    L.log("INJECT frame " .. L.frame)
  end)
end

L.on_frame(function(f)
  reached = reached or (warped and u32(CUR) == target)  -- latched: a short chunk may move on by itself
  if VIEW and reached and not ops and f % 100 == 0 and L.route_done() then
    L.press("circle", 6)  -- the host waits at its talk/move menu until a choice is made
  end
  -- with auto.lua (WATCH=1) a page is done when the typing stopped, not after a fixed wait
  local typed = DRAWN_AT and DRAWN_AT > page_from and f - DRAWN_AT >= 26
  if WATCH and shot_at and page > 1 and not typed and f - page_from == 30 and DRAWN_AT <= page_from then
    L.press("circle", 6)  -- the last press came too early
    page_from = f
  end
  if shot_at and (f >= shot_at or typed) then
    L.shot("view_" .. shot_name .. (page > 1 and "_p" .. page or ""))
    L.press("circle", 6)  -- next page or next string
    shot_at, page, page_from = f + (VIEW_WAIT or 90), page + 1, f
  end
  mem()[FLAG % 0x200000] = reached and 1 or 0
  if SCENE_FLAG then
    local ok = mem()[SCENE_FLAG % 0x200000] == SCENE_VAL
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. f)
      last = ok
    end
  end
end)
