# Realistic Roblox shop

Grow a Garden style stall with 2022 studs. Every piece is its own Part so you can recolor, resize, or delete anything in Explorer.

It is placed at **(0, -5, 257.5)**, not at spawn.

## What you get

- Open wooden stall, blue-and-white striped canopy, planters
- Front **BUY** sign
- Marmalade bottles on the **back** shelves and back desk
- Cash register on the **back** desk
- 2022 stud material on building parts (asset `13719188279`)

## How to add it to your place

1. Open your place in Roblox Studio.
2. In Explorer, create a **Script** under **ServerScriptService**.
3. Paste the full contents of `RealisticShopBuilder.lua`.
4. Press **Play**. `Workspace.RealisticShop` appears at `(0, -5, 257.5)`.
5. Select **RealisticShop**, copy it (`Ctrl+C`).
6. Stop Play, paste into Workspace (`Ctrl+V`).
7. Delete the builder Script so it does not rebuild every time you play.

## Tweaks at the top of the script

```lua
local CONFIG = {
    Position = Vector3.new(0, -5, 257.5),
    YawDegrees = 0,
    Use2022Studs = true,
    StudAssetId = 13719188279,
    RebuildIfExists = true,
}
```

Folders under `RealisticShop`: `Structure`, `Counter`, `Roof`, `BuySign`, `BackStock`.
