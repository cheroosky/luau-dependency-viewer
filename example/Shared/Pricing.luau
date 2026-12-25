local function total(items)
    local sum = 0
    for _, price in items do
        sum += price
    end
    return sum
end
return { total = total }
