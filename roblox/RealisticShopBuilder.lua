--[[
	RealisticShopBuilder.lua
	Grow a Garden style stall. Drop this Script into ServerScriptService and press Play.

	Builds Workspace.RealisticShop at (0, -5, 257.5), not at spawn.

	After it builds: copy RealisticShop, stop Play, paste it into Workspace,
	then delete this script so it does not rebuild every session.

	Every piece is a separate Part so you can recolor, resize, or delete it.
	Structural parts use 2022 studs (asset 13719188279).
]]

local AssetService = game:GetService("AssetService")
local InsertService = game:GetService("InsertService")
local MaterialService = game:GetService("MaterialService")
local Workspace = game:GetService("Workspace")

local CONFIG = {
	Position = Vector3.new(0, -5, 257.5),
	YawDegrees = 0,
	Use2022Studs = true,
	StudAssetId = 13719188279,
	RebuildIfExists = true,
}

local STUD_NAME = ""
local STUD_BASE = Enum.Material.Plastic

local PALETTE = {
	Dirt = Color3.fromRGB(106, 78, 48),
	Floor = Color3.fromRGB(163, 112, 62),
	PlankDark = Color3.fromRGB(120, 78, 42),
	PlankLight = Color3.fromRGB(186, 132, 74),
	Post = Color3.fromRGB(92, 58, 28),
	Wall = Color3.fromRGB(214, 162, 96),
	StripeBlue = Color3.fromRGB(72, 156, 230),
	StripeWhite = Color3.fromRGB(245, 248, 255),
	CanopyEdge = Color3.fromRGB(48, 108, 186),
	Grass = Color3.fromRGB(86, 176, 62),
	Leaf = Color3.fromRGB(58, 148, 48),
	FlowerPink = Color3.fromRGB(255, 120, 168),
	FlowerYellow = Color3.fromRGB(255, 214, 64),
	FlowerRed = Color3.fromRGB(230, 64, 64),
	Pot = Color3.fromRGB(196, 92, 54),
	SignYellow = Color3.fromRGB(255, 214, 64),
	SignWood = Color3.fromRGB(120, 78, 36),
	BuyRed = Color3.fromRGB(220, 36, 40),
	Metal = Color3.fromRGB(168, 172, 178),
	DarkMetal = Color3.fromRGB(52, 56, 62),
	Screen = Color3.fromRGB(72, 196, 110),
	BottleGlass = Color3.fromRGB(210, 230, 200),
	Marmalade = Color3.fromRGB(232, 108, 18),
	MarmaladeDark = Color3.fromRGB(186, 72, 12),
	LidGold = Color3.fromRGB(212, 164, 56),
	Label = Color3.fromRGB(248, 236, 210),
	LabelTrim = Color3.fromRGB(140, 42, 28),
}

local function load2022Studs()
	if not CONFIG.Use2022Studs then
		return
	end

	for _, item in ipairs(MaterialService:GetDescendants()) do
		if item:IsA("MaterialVariant") and (string.find(string.lower(item.Name), "stud") or item.Name == "2022 Studs") then
			STUD_NAME = item.Name
			STUD_BASE = item.BaseMaterial
			return
		end
	end

	local loaded = nil
	local ok = pcall(function()
		loaded = AssetService:LoadAssetAsync(CONFIG.StudAssetId)
	end)
	if not ok or not loaded then
		ok = pcall(function()
			loaded = InsertService:LoadAsset(CONFIG.StudAssetId)
		end)
	end
	if not ok or not loaded then
		warn("[RealisticShop] Could not load 2022 stud material " .. tostring(CONFIG.StudAssetId) .. ". Shop still builds in Plastic.")
		return
	end

	local variant = loaded:FindFirstChildWhichIsA("MaterialVariant", true)
	if variant then
		variant.Parent = MaterialService
		STUD_NAME = variant.Name
		STUD_BASE = variant.BaseMaterial
	else
		warn("[RealisticShop] Stud asset loaded but no MaterialVariant was inside it.")
	end
	loaded:Destroy()
end

local function finishPart(part, opts)
	opts = opts or {}
	part.Anchored = true
	part.CanCollide = opts.CanCollide ~= false
	part.CanTouch = opts.CanTouch == true
	part.CastShadow = opts.CastShadow ~= false
	part.TopSurface = Enum.SurfaceType.Smooth
	part.BottomSurface = Enum.SurfaceType.Smooth
	part.LeftSurface = Enum.SurfaceType.Smooth
	part.RightSurface = Enum.SurfaceType.Smooth
	part.FrontSurface = Enum.SurfaceType.Smooth
	part.BackSurface = Enum.SurfaceType.Smooth
	if opts.Transparency then
		part.Transparency = opts.Transparency
	end
	if opts.Reflectance then
		part.Reflectance = opts.Reflectance
	end
	if opts.Studs == false then
		return part
	end
	if STUD_NAME ~= "" then
		part.Material = STUD_BASE
		part.MaterialVariant = STUD_NAME
	else
		part.Material = opts.Material or Enum.Material.Plastic
	end
	return part
end

local function box(parent, name, cframe, size, color, opts)
	opts = opts or {}
	local part = Instance.new("Part")
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = opts.Material or Enum.Material.Plastic
	part.Parent = parent
	return finishPart(part, opts)
end

local function aabb(parent, name, x0, y0, z0, x1, y1, z1, color, opts)
	local minV = Vector3.new(math.min(x0, x1), math.min(y0, y1), math.min(z0, z1))
	local maxV = Vector3.new(math.max(x0, x1), math.max(y0, y1), math.max(z0, z1))
	local size = maxV - minV
	local center = (minV + maxV) * 0.5
	return box(parent, name, CFrame.new(center), size, color, opts)
end

local function cylinder(parent, name, height, diameter, position, color, opts)
	opts = opts or {}
	local part = Instance.new("Part")
	part.Name = name
	part.Shape = Enum.PartType.Cylinder
	part.Size = Vector3.new(height, diameter, diameter)
	part.CFrame = CFrame.new(position) * CFrame.Angles(0, 0, math.rad(90))
	part.Color = color
	part.Material = opts.Material or Enum.Material.Plastic
	part.Parent = parent
	return finishPart(part, opts)
end

local function addBuyGui(part, face)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "BuyGui_" .. tostring(face)
	gui.Face = face
	gui.LightInfluence = 0.1
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 70
	gui.Parent = part

	local inner = Instance.new("Frame")
	inner.Name = "Inner"
	inner.Size = UDim2.fromScale(1, 1)
	inner.BackgroundColor3 = PALETTE.SignYellow
	inner.BorderSizePixel = 0
	inner.Parent = gui

	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.08, 0)
	pad.PaddingBottom = UDim.new(0.08, 0)
	pad.PaddingLeft = UDim.new(0.06, 0)
	pad.PaddingRight = UDim.new(0.06, 0)
	pad.Parent = inner

	local label = Instance.new("TextLabel")
	label.Name = "BuyText"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.FredokaOne
	label.Text = "BUY"
	label.TextColor3 = PALETTE.BuyRed
	label.TextStrokeTransparency = 0.3
	label.TextStrokeColor3 = Color3.fromRGB(80, 20, 16)
	label.TextScaled = true
	label.Parent = inner
end

local function addLabelGui(part, face, title, subtitle)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "BottleLabel_" .. tostring(face)
	gui.Face = face
	gui.LightInfluence = 0.25
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 80
	gui.Parent = part

	local bg = Instance.new("Frame")
	bg.Name = "Paper"
	bg.Size = UDim2.fromScale(1, 1)
	bg.BackgroundColor3 = PALETTE.Label
	bg.BorderSizePixel = 0
	bg.Parent = gui

	local titleLabel = Instance.new("TextLabel")
	titleLabel.Name = "Title"
	titleLabel.BackgroundTransparency = 1
	titleLabel.Position = UDim2.fromScale(0.06, 0.08)
	titleLabel.Size = UDim2.fromScale(0.88, 0.42)
	titleLabel.Font = Enum.Font.FredokaOne
	titleLabel.Text = title
	titleLabel.TextColor3 = PALETTE.LabelTrim
	titleLabel.TextScaled = true
	titleLabel.Parent = bg

	local sub = Instance.new("TextLabel")
	sub.Name = "Subtitle"
	sub.BackgroundTransparency = 1
	sub.Position = UDim2.fromScale(0.08, 0.52)
	sub.Size = UDim2.fromScale(0.84, 0.36)
	sub.Font = Enum.Font.Gotham
	sub.Text = subtitle
	sub.TextColor3 = Color3.fromRGB(92, 54, 28)
	sub.TextScaled = true
	sub.Parent = bg
end

local function makeBottle(parent, name, x, yBottom, z, height, diameter, fillColor, labeled)
	local glass = cylinder(parent, name .. "_Glass", height, diameter, Vector3.new(x, yBottom + height * 0.5, z), PALETTE.BottleGlass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.38,
		Reflectance = 0.1,
	})
	cylinder(parent, name .. "_Fill", height * 0.78, diameter * 0.78, Vector3.new(x, yBottom + height * 0.42, z), fillColor, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(parent, name .. "_Neck", height * 0.22, diameter * 0.42, Vector3.new(x, yBottom + height + height * 0.08, z), PALETTE.BottleGlass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.38,
		Reflectance = 0.1,
	})
	cylinder(parent, name .. "_Lid", height * 0.1, diameter * 0.48, Vector3.new(x, yBottom + height + height * 0.22, z), PALETTE.LidGold, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
	})
	if labeled then
		local label = box(
			parent,
			name .. "_Label",
			CFrame.new(x, yBottom + height * 0.48, z + diameter * 0.48),
			Vector3.new(diameter * 0.7, height * 0.42, 0.05),
			PALETTE.Label,
			{ Studs = false, Material = Enum.Material.SmoothPlastic, CanCollide = false }
		)
		addLabelGui(label, Enum.NormalId.Front, "MARMALADE", "ORANGE")
	end
	return glass
end

local function flower(parent, name, x, y, z, bloom)
	cylinder(parent, name .. "_Stem", 0.7, 0.12, Vector3.new(x, y + 0.35, z), PALETTE.Leaf, { CanCollide = false })
	cylinder(parent, name .. "_Bloom", 0.22, 0.42, Vector3.new(x, y + 0.78, z), bloom, { CanCollide = false })
	cylinder(parent, name .. "_Center", 0.12, 0.18, Vector3.new(x, y + 0.90, z), PALETTE.FlowerYellow, { CanCollide = false })
end

local function buildStructure(root)
	local folder = Instance.new("Folder")
	folder.Name = "Structure"
	folder.Parent = root

	aabb(folder, "DirtPad", -7.0, 0.00, -6.0, 7.0, 0.25, 6.5, PALETTE.Dirt)
	aabb(folder, "Floor", -6.0, 0.25, -5.0, 6.0, 0.75, 5.0, PALETTE.Floor)

	for i = 1, 6 do
		local z0 = -5.0 + (i - 1) * 1.66
		local color = PALETTE.PlankLight
		if i % 2 == 0 then
			color = PALETTE.PlankDark
		end
		aabb(folder, "FloorPlank_" .. i, -6.0, 0.75, z0, 6.0, 0.95, z0 + 1.66, color)
	end

	aabb(folder, "BackWall", -6.0, 0.75, -5.0, 6.0, 8.00, -4.5, PALETTE.Wall)
	aabb(folder, "LeftWall", -6.0, 0.75, -5.0, -5.5, 8.00, 3.5, PALETTE.Wall)
	aabb(folder, "RightWall", 5.5, 0.75, -5.0, 6.0, 8.00, 3.5, PALETTE.Wall)

	local posts = {
		{ "PostFrontLeft", -5.75, 4.75 },
		{ "PostFrontRight", 5.75, 4.75 },
		{ "PostRearLeft", -5.75, -4.75 },
		{ "PostRearRight", 5.75, -4.75 },
	}
	for _, p in ipairs(posts) do
		aabb(folder, p[1], p[2] - 0.35, 0.75, p[3] - 0.35, p[2] + 0.35, 8.25, p[3] + 0.35, PALETTE.Post)
	end

	aabb(folder, "FrontLeftPlanter", -6.4, 0.25, 4.6, -4.2, 1.15, 6.1, PALETTE.Pot)
	aabb(folder, "FrontRightPlanter", 4.2, 0.25, 4.6, 6.4, 1.15, 6.1, PALETTE.Pot)
	aabb(folder, "PlanterSoilLeft", -6.2, 1.15, 4.75, -4.4, 1.35, 5.95, PALETTE.Dirt)
	aabb(folder, "PlanterSoilRight", 4.4, 1.15, 4.75, 6.2, 1.35, 5.95, PALETTE.Dirt)
	aabb(folder, "PlanterGrassLeft", -6.2, 1.35, 4.75, -4.4, 1.55, 5.95, PALETTE.Grass)
	aabb(folder, "PlanterGrassRight", 4.4, 1.35, 4.75, 6.2, 1.55, 5.95, PALETTE.Grass)

	flower(folder, "FlowerL1", -5.7, 1.55, 5.2, PALETTE.FlowerPink)
	flower(folder, "FlowerL2", -5.0, 1.55, 5.45, PALETTE.FlowerRed)
	flower(folder, "FlowerR1", 5.0, 1.55, 5.2, PALETTE.FlowerYellow)
	flower(folder, "FlowerR2", 5.7, 1.55, 5.45, PALETTE.FlowerPink)
end

local function buildCounter(root)
	local folder = Instance.new("Folder")
	folder.Name = "Counter"
	folder.Parent = root

	aabb(folder, "CounterBase", -5.5, 0.95, 3.2, 5.5, 3.00, 5.0, PALETTE.PlankDark)
	aabb(folder, "CounterFront", -5.5, 0.95, 5.0, 5.5, 3.00, 5.4, PALETTE.PlankLight)
	aabb(folder, "CounterTop", -5.7, 3.00, 3.0, 5.7, 3.40, 5.5, PALETTE.PlankLight)
	aabb(folder, "CounterStripe", -5.5, 1.85, 5.4, 5.5, 2.25, 5.55, PALETTE.StripeBlue)
end

local function buildRoof(root)
	local folder = Instance.new("Folder")
	folder.Name = "Roof"
	folder.Parent = root

	aabb(folder, "CanopyFrame", -6.4, 8.00, -5.4, 6.4, 8.35, 6.2, PALETTE.CanopyEdge)

	local stripeCount = 8
	local stripeWidth = 12.4 / stripeCount
	for i = 1, stripeCount do
		local color = PALETTE.StripeWhite
		if i % 2 == 1 then
			color = PALETTE.StripeBlue
		end
		local x0 = -6.2 + (i - 1) * stripeWidth
		local canopyCF = CFrame.new(x0 + stripeWidth * 0.5, 8.85, 0.4) * CFrame.Angles(math.rad(-12), 0, 0)
		box(folder, "CanopyStripe_" .. i, canopyCF, Vector3.new(stripeWidth - 0.06, 0.22, 12.2), color)
	end

	aabb(folder, "CanopyValance", -6.3, 7.15, 6.05, 6.3, 8.10, 6.35, PALETTE.CanopyEdge)
	box(folder, "CanopyLeftArm", CFrame.new(-5.75, 7.2, 5.3) * CFrame.Angles(math.rad(28), 0, 0), Vector3.new(0.3, 0.3, 3.4), PALETTE.Post)
	box(folder, "CanopyRightArm", CFrame.new(5.75, 7.2, 5.3) * CFrame.Angles(math.rad(28), 0, 0), Vector3.new(0.3, 0.3, 3.4), PALETTE.Post)
end

local function buildBuySign(root)
	local folder = Instance.new("Folder")
	folder.Name = "BuySign"
	folder.Parent = root

	aabb(folder, "SignBoard", -2.6, 6.4, 5.55, 2.6, 8.2, 5.95, PALETTE.SignYellow)
	aabb(folder, "SignFrameTop", -2.75, 8.2, 5.50, 2.75, 8.4, 6.05, PALETTE.SignWood)
	aabb(folder, "SignFrameBottom", -2.75, 6.2, 5.50, 2.75, 6.4, 6.05, PALETTE.SignWood)
	aabb(folder, "SignFrameLeft", -2.75, 6.2, 5.50, -2.55, 8.4, 6.05, PALETTE.SignWood)
	aabb(folder, "SignFrameRight", 2.55, 6.2, 5.50, 2.75, 8.4, 6.05, PALETTE.SignWood)
	aabb(folder, "SignHookLeft", -2.2, 8.4, 5.4, -1.8, 9.0, 5.8, PALETTE.Post)
	aabb(folder, "SignHookRight", 1.8, 8.4, 5.4, 2.2, 9.0, 5.8, PALETTE.Post)

	addBuyGui(folder.SignBoard, Enum.NormalId.Front)
	addBuyGui(folder.SignBoard, Enum.NormalId.Back)
end

local function buildBackStock(root)
	local folder = Instance.new("Folder")
	folder.Name = "BackStock"
	folder.Parent = root

	aabb(folder, "BackDesk", -4.4, 0.95, -4.5, 4.4, 2.70, -2.6, PALETTE.PlankDark)
	aabb(folder, "BackDeskTop", -4.6, 2.70, -4.5, 4.6, 3.05, -2.4, PALETTE.PlankLight)

	aabb(folder, "CashMat", -1.1, 3.05, -4.15, 1.1, 3.12, -2.85, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "RegisterBody", -0.85, 3.12, -4.05, 0.85, 4.05, -3.05, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "RegisterScreen", -0.65, 4.05, -3.95, 0.65, 4.85, -3.55, PALETTE.Screen, { Studs = false, Material = Enum.Material.Neon })
	aabb(folder, "RegisterDrawer", -0.70, 3.20, -3.05, 0.70, 3.70, -2.72, PALETTE.Metal, { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "RegisterButtonRow", -0.55, 3.95, -3.50, 0.55, 4.08, -3.15, Color3.fromRGB(40, 44, 48), { Studs = false, Material = Enum.Material.SmoothPlastic })

	aabb(folder, "ShelfLow", -5.2, 3.55, -4.5, 5.2, 3.80, -3.5, PALETTE.PlankDark)
	aabb(folder, "ShelfMid", -5.2, 5.35, -4.5, 5.2, 5.60, -3.5, PALETTE.PlankDark)
	aabb(folder, "ShelfHigh", -5.2, 7.05, -4.5, 5.2, 7.30, -3.5, PALETTE.PlankDark)

	local fills = {
		PALETTE.Marmalade,
		PALETTE.MarmaladeDark,
		Color3.fromRGB(248, 168, 48),
		PALETTE.Marmalade,
		Color3.fromRGB(200, 64, 36),
		PALETTE.MarmaladeDark,
	}

	for i = 1, 6 do
		local x = -4.4 + (i - 1) * 1.75
		makeBottle(folder, "JarLow_" .. i, x, 3.80, -4.00, 1.15, 0.72, fills[((i - 1) % #fills) + 1], false)
		makeBottle(folder, "JarMid_" .. i, x, 5.60, -4.00, 1.15, 0.72, fills[((i + 1) % #fills) + 1], false)
		makeBottle(folder, "JarHigh_" .. i, x, 7.30, -4.00, 1.05, 0.68, fills[((i + 2) % #fills) + 1], false)
	end

	makeBottle(folder, "DisplayLeft", -3.2, 3.05, -3.35, 2.15, 1.15, PALETTE.Marmalade, true)
	makeBottle(folder, "DisplayRight", 3.2, 3.05, -3.35, 2.15, 1.15, PALETTE.MarmaladeDark, true)
end

local function build()
	load2022Studs()

	local existing = Workspace:FindFirstChild("RealisticShop")
	if existing then
		if CONFIG.RebuildIfExists then
			existing:Destroy()
		else
			return existing
		end
	end

	local shop = Instance.new("Model")
	shop.Name = "RealisticShop"

	local pivotPart = box(shop, "Pivot", CFrame.new(0, 0.12, 0), Vector3.new(0.4, 0.24, 0.4), PALETTE.Dirt, { CanCollide = false })
	shop.PrimaryPart = pivotPart

	buildStructure(shop)
	buildCounter(shop)
	buildRoof(shop)
	buildBuySign(shop)
	buildBackStock(shop)

	shop.Parent = Workspace
	shop:PivotTo(CFrame.new(CONFIG.Position) * CFrame.Angles(0, math.rad(CONFIG.YawDegrees), 0))
	shop:SetAttribute("Use2022Studs", STUD_NAME ~= "")
	shop:SetAttribute("StudMaterialName", STUD_NAME)

	print("[RealisticShop] Built at " .. tostring(CONFIG.Position) .. ". Studs: " .. (STUD_NAME ~= "" and STUD_NAME or "fallback Plastic"))
	return shop
end

build()
