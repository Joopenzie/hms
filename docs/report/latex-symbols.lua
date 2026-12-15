-- Render symbols that the Latin Modern text font lacks as LaTeX math (#21).
-- Only used for the PDF; the Markdown keeps the Unicode characters.
local symbols = { ["→"] = "\\ensuremath{\\rightarrow}", ["×"] = "\\ensuremath{\\times}", ["σ"] = "\\ensuremath{\\sigma}" }

function Str(el)
  local parts, buffer = {}, ""
  for _, code in utf8.codes(el.text) do
    local ch = utf8.char(code)
    if symbols[ch] then
      if buffer ~= "" then table.insert(parts, pandoc.Str(buffer)); buffer = "" end
      table.insert(parts, pandoc.RawInline("latex", symbols[ch]))
    else
      buffer = buffer .. ch
    end
  end
  if #parts == 0 then return nil end
  if buffer ~= "" then table.insert(parts, pandoc.Str(buffer)) end
  return parts
end
