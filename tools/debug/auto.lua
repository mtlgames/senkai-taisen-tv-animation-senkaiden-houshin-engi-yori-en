-- Player for tools/debug/qa.py: reads what the game draws, shoots each finished page once and presses on.
-- Load it after warp.lua (needs emu.py --debugger).
--   SEED=n        another way through menus and choices
--   IDLE=n        frames without a new character that end a page (default 24)
--   REPEATS=n     stop after this many pages in a row that were seen before (default 24)
--   QUIET=n       stop when nothing was drawn for this many frames (default 900)
--   STAY=1        go on when the scene hands over to another one
--   KEEP=1        take a shot of repeated pages, too
--   WATCH=1       only log what is drawn; DRAWN_AT is the frame of the last character (for view.py --auto)
-- log.txt: "DRAW <address> <hex bytes>" per piece of text as it was read, "PAGE <shot> <frame>" when it stood finished,
-- "REPEAT <frame>" for a page seen before, "END <reason>".
local DRAW_CHAR, DRAW_AT = 0x80034FC4, 0x80035B48  -- a0 = the character / the string; the same entries on both builds
local LOAD, CUR = 0x80041D24, 0x800CF67C
local mem = function() return PCSX.getMemPtr() end

local run, start, at = {}, nil, nil  -- the piece being drawn: bytes, first address, address expected next
local page, drawn = {}, nil          -- pieces since the last page, frame of the last character
local seen, pages, repeats, active = {}, 0, 0, false
local seed = SEED or 1
local quiet_from = 0

local function flush()
  if start then
    local hex = table.concat(run)
    page[#page + 1] = hex
    L.log(string.format("DRAW %08x %s", start, hex))
  end
  run, start, at = {}, nil, nil
end

local function size(m, o)
  local c = m[o]
  return (c >= 0x20 and c < 0x7F) and 1 or 2
end

L.on_exec(DRAW_CHAR, function()
  if not active then return end
  local a = PCSX.getRegisters().GPR.n.a0 % 2^32
  local m, o = mem(), a % 0x200000
  if a ~= at then flush(); start = a end
  local n = size(m, o)
  for i = 0, n - 1 do run[#run + 1] = string.format("%02x", m[o + i]) end
  at = a + n
  drawn = L.frame
end)

local last_at = {}
L.on_exec(DRAW_AT, function()
  if not active then return end
  local a = PCSX.getRegisters().GPR.n.a0 % 2^32
  local m, o, out = mem(), a % 0x200000, {}
  for i = 0, 79 do
    if m[o + i] < 0x20 then break end
    out[#out + 1] = string.format("%02x", m[o + i])
  end
  local hex = table.concat(out)
  if last_at[a] == hex then return end  -- menus draw the same string again and again
  last_at[a] = hex
  if hex ~= "" then
    page[#page + 1] = hex
    L.log(string.format("DRAW %08x %s", a, hex))
    drawn = L.frame
  end
end)

-- a battle model is read: archive (0, 1) and its entry there, as in tools/hmd.py
L.on_exec(0x80055AE0, function()
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("MODEL HMD%d %d frame %d", tonumber(r.s1), tonumber(r.s0), L.frame))
end)

local first, leaving
L.on_exec(LOAD, function()
  local a = PCSX.getRegisters().GPR.n.a0 % 2^32
  if active and not STAY and a % 65536 >= 10 and a ~= first then leaving = a end
end)

local function random(n)
  seed = (seed * 1103515245 + 12345) % 2147483648
  return math.floor(seed / 65536) % n
end

-- A list of answers or topics is drawn string by string, dialogue letter by letter. menu() gives its strings in the
-- order drawn, or nil. choose() works through a list: the same answer again while it brings up new pages, then the
-- next one; "Move" leaves the scene, so it comes last. false = every answer was tried.
local MOVE = { ["4d6f7665"] = true, ["88daf3ae"] = true, ["88da93ae"] = true }  -- Move, 移動
local menus, news = {}, true
function menu(pieces)
  local out, known = {}, {}
  for _, hex in ipairs(pieces) do
    if #hex >= 6 and hex:sub(-4) ~= "1b00" and hex:sub(-4) ~= "0000" then
      if #hex > 100 then return nil end
      if not known[hex] then known[hex] = true; out[#out + 1] = hex end
    end
  end
  if #out < 2 or #pieces > 60 * #out then return nil end
  return out
end
function choose(options)
  local sorted = {}
  for i, o in ipairs(options) do sorted[i] = o end
  table.sort(sorted)
  local key = table.concat(sorted, " ")
  local m = menus[key]
  if not m then
    m = { at = (seed - 1) % #options, tried = 0, list = {} }
    for i, o in ipairs(options) do if not MOVE[o] then m.list[#m.list + 1] = i - 1 end end
    for i, o in ipairs(options) do if MOVE[o] then m.last = i - 1 end end
    if #m.list > 0 then m.at = m.at % #m.list end
    menus[key] = m
  elseif not news then
    m.at, m.tried = m.at + 1, m.tried + 1
  end
  news = false
  if m.tried < #m.list then return m.list[m.at % #m.list + 1] end
  if m.last and not m.left then m.left = true; return m.last end
  return false
end

local function stop(why)
  flush()
  L.log("END " .. why .. " frame " .. L.frame .. " pages " .. pages)
  active = false
  L.stop()
end

L.on_frame(function(f)
  if not active then
    if mem()[0xC6A05] == 1 and not first then  -- warp.lua: the target script is current
      local m, o = mem(), CUR % 0x200000
      first = m[o] + m[o + 1] * 256 + m[o + 2] * 65536 + m[o + 3] * 16777216
      active, quiet_from = true, f
    end
    return
  end
  DRAWN_AT = drawn
  if WATCH then  -- warp.lua's string viewer drives; only log what is drawn
    if drawn and f - drawn == 8 then flush() end
    return
  end
  if drawn and f - drawn >= (IDLE or 24) then
    flush()
    local key, again = table.concat(page, " "), true
    if key ~= "" and not seen[key] then again, seen[key] = false, true end
    if not again or KEEP then
      pages = pages + 1
      local name = string.format("p%04d", pages)
      L.shot(name)
      L.log("PAGE " .. name .. " " .. f)
    else
      L.log("REPEAT " .. f)
    end
    local options = menu(page)
    if options and again and chosen and f - chosen < 100 then  -- the list draws itself again while an answer is taken
      page, drawn, quiet_from = {}, nil, f
      return
    end
    chosen = options and f
    repeats = again and repeats + 1 or 0
    if not options and not again then news = true end
    page, drawn, quiet_from = {}, nil, f
    if leaving then return stop(string.format("scene %d_%03d", leaving % 65536, math.floor(leaving / 65536))) end
    if repeats >= (REPEATS or 24) then return stop("repeats") end
    local steps = options and choose(options, again) or nil
    if steps == false then return stop("menu done") end
    if steps then
      if steps > 0 then L.press("-", 30) end  -- keys are lost while the list opens
      for _ = 1, steps do
        L.press("down", 5)
        L.press("-", 12)
      end
      chosen = f + 30 + 17 * steps
    elseif repeats > 2 then  -- a screen that is no list of strings
      local keys = { "down", "down", "down", "right", "up", "left" }
      for _ = 1, random(4) + 1 do
        L.press(keys[random(#keys) + 1], 4)
        L.press("-", 8)
      end
    end
    L.press("circle", 5)
    L.press("-", 6)
  elseif not drawn and L.route_done() and (f - quiet_from) % 60 == 59 then
    if leaving then return stop(string.format("scene %d_%03d", leaving % 65536, math.floor(leaving / 65536))) end
    if f - quiet_from > (QUIET or 900) then return stop("quiet") end
    L.press((f - quiet_from) % 240 == 239 and "start" or "circle", 5)
  end
end)
