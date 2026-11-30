local BASE64_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
local BASE64_VALUES = {}
for index = 1, #BASE64_ALPHABET do
  BASE64_VALUES[BASE64_ALPHABET:sub(index, index)] = index - 1
end

local function decode_base64(value)
  local output = {}
  local accumulator, bits = 0, 0
  for index = 1, #value do
    local digit = BASE64_VALUES[value:sub(index, index)]
    if digit then
      accumulator = accumulator * 64 + digit
      bits = bits + 6
      if bits >= 8 then
        bits = bits - 8
        local divisor = 2 ^ bits
        output[#output + 1] = string.char(math.floor(accumulator / divisor) % 256)
        accumulator = accumulator % divisor
      end
    end
  end
  return table.concat(output)
end

local function encode_base64(value)
  local output = {}
  for index = 1, #value, 3 do
    local first = value:byte(index)
    local second = value:byte(index + 1) or 0
    local third = value:byte(index + 2) or 0
    local triple = first * 65536 + second * 256 + third
    local digits = {
      math.floor(triple / 262144) % 64,
      math.floor(triple / 4096) % 64,
      math.floor(triple / 64) % 64,
      triple % 64,
    }
    output[#output + 1] = BASE64_ALPHABET:sub(digits[1] + 1, digits[1] + 1)
    output[#output + 1] = BASE64_ALPHABET:sub(digits[2] + 1, digits[2] + 1)
    output[#output + 1] = index + 1 <= #value
      and BASE64_ALPHABET:sub(digits[3] + 1, digits[3] + 1) or "="
    output[#output + 1] = index + 2 <= #value
      and BASE64_ALPHABET:sub(digits[4] + 1, digits[4] + 1) or "="
  end
  return table.concat(output)
end

local SVG_ATTRIBUTE_CASE = {
  viewbox = "viewBox",
  preserveaspectratio = "preserveAspectRatio",
  pathlength = "pathLength",
  gradientunits = "gradientUnits",
  gradienttransform = "gradientTransform",
  patternunits = "patternUnits",
  patterncontentunits = "patternContentUnits",
  patterntransform = "patternTransform",
  markerwidth = "markerWidth",
  markerheight = "markerHeight",
  refx = "refX",
  refy = "refY",
  textlength = "textLength",
  lengthadjust = "lengthAdjust",
}

local function restore_svg_attribute_case(svg)
  for lowered, proper in pairs(SVG_ATTRIBUTE_CASE) do
    svg = svg:gsub("([%s<])" .. lowered .. "%s*=", "%1" .. proper .. "=")
  end
  return svg
end

local SVG_DATA_PREFIX = "data:image/svg+xml;base64,"

function Image(image)
  local target = image.src
  if target:sub(1, #SVG_DATA_PREFIX) ~= SVG_DATA_PREFIX then
    return nil
  end
  local svg = decode_base64(target:sub(#SVG_DATA_PREFIX + 1))
  local repaired = restore_svg_attribute_case(svg)
  if repaired == svg then
    return nil
  end
  image.src = SVG_DATA_PREFIX .. encode_base64(repaired)
  return image
end

local function first_header(blocks)
  for _, block in ipairs(blocks) do
    if block.t == "Header" then
      return block
    end
    if block.t == "Div" then
      local header = first_header(block.content)
      if header then
        return header
      end
    end
  end
end

local function has_class(block, name)
  for _, class in ipairs(block.classes) do
    if class == name then
      return true
    end
  end
  return false
end

local function preserve_div_ids(blocks)
  for _, block in ipairs(blocks) do
    if block.t == "Div" then
      if block.identifier ~= "" then
        local header = first_header(block.content)
        if header then
          header.identifier = block.identifier
        end
      end
      preserve_div_ids(block.content)
    end
  end
end

local function flatten_divs(blocks)
  local flattened = {}
  for _, block in ipairs(blocks) do
    if block.t == "Div" then
      for _, child in ipairs(flatten_divs(block.content)) do
        table.insert(flattened, child)
      end
    else
      table.insert(flattened, block)
    end
  end
  return flattened
end

function Pandoc(doc)
  local blocks = doc.blocks
  while #blocks == 1 and blocks[1].t == "Div" and has_class(blocks[1], "sheet") do
    blocks = blocks[1].content
  end
  preserve_div_ids(blocks)

  -- Pandoc's HTML reader drops article IDs. Recover the unit root from the
  -- first section ID in the following chapter body; the glossary has no H2.
  for index, block in ipairs(blocks) do
    if block.t == "Div" and has_class(block, "chapter-head") then
      local body = blocks[index + 1]
      if body and body.t == "Div" and has_class(body, "chapter-body") then
        local heading = first_header(block.content)
        local body_heading = first_header(body.content)
        if heading and body_heading then
          local id = body_heading.identifier
          local root = id:match("^(kicad%-front)") or
            id:match("^(kicad%-ch%d+)") or
            id:match("^(kicad%-apx[a-z])") or
            (heading.content[1] and heading.content[1].text == "术语表" and "kicad-apxd")
          if root then
            heading.identifier = root
          end
        elseif heading then
          heading.identifier = "kicad-apxd"
        end
      end
    end
  end

  doc.blocks = flatten_divs(blocks)
  return doc
end

