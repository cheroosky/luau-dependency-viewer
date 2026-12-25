local Inventory = require(script.Parent.Shared.Inventory)
local Pricing = require("./Shared/Pricing")
print(Pricing.total(Inventory.items))
