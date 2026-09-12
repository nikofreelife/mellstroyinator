# Realistic Roblox shop

A wooden market stall you can insert into a Roblox place. Every piece is its own Part so you can recolor, resize, or delete anything in Explorer.

## What you get

- Shop structure (floor, walls, window, posts, counter, roof, striped awning)
- Interior shelves with jam jars, register, chalkboard
- **2022 stud material** on building parts (asset `13719188279`)
- **BUY** sign on the front (SurfaceGui plus 3D letter parts)
- **Marmalade bottle** standing on a crate on the right side of the stall

Glass, neon, metal details, and labels stay smooth so they still look like glass and paint.

## How to add it to your place

1. Open your place in Roblox Studio.
2. In Explorer, create a **Script** under **ServerScriptService**.
3. Paste the full contents of `RealisticShopBuilder.lua`.
4. Press **Play**. `Workspace.RealisticShop` appears at the origin.
5. Select **RealisticShop**, copy it (`Ctrl+C`).
6. Stop Play, paste into Workspace (`Ctrl+V`).
7. Delete the builder Script so it does not rebuild every time you play.
8. Move the model with the Move tool (pivot is on the floor center).

## Tweaks at the top of the script

```lua
local CONFIG = {
    Position = Vector3.new(0, 0, 0), -- where the stall sits
    YawDegrees = 0,                  -- rotation around Y
    Use2022Studs = true,
    StudAssetId = 13719188279,
    RebuildIfExists = true,
}
```

Change a part: click it in the viewport or open folders under `RealisticShop` (`Structure`, `Counter`, `Roof`, `Interior`, `BuySign`, `MarmaladeBottle`). Color, Size, Material, and MaterialVariant are all editable.

To change the BUY text, edit `BuySign/SignBoard/BuyGui_Front/Border/Inner/BuyText`.
To change the bottle label, edit `MarmaladeBottle/BottleLabel/BottleLabel_Front/Paper`.
