--[[
	RealisticShopBuilder.lua
	Drop this Script into ServerScriptService and press Play.
	A model named "RealisticShop" appears in Workspace.

	After it builds: copy RealisticShop, stop Play, paste it into Workspace,
	then delete this script so it does not rebuild every session.

	Every piece is a separate Part (or WedgePart) so you can recolor, resize,
	or delete anything in Explorer. Structural parts use 2022 studs
	(asset 13719188279). Glass, neon, and sign faces stay smooth.

	Move the whole stall with the RealisticShop model's pivot.
]]

local AssetService = game:GetService("AssetService")
local InsertService = game:GetService("InsertService")
local MaterialService = game:GetService("MaterialService")
local Workspace = game:GetService("Workspace")

local CONFIG = {
	Position = Vector3.new(0, 0, 0),
	YawDegrees = 0,
	Use2022Studs = true,
	StudAssetId = 13719188279,
	RebuildIfExists = true,
}

local STUD_NAME = ""
local STUD_BASE = Enum.Material.Plastic

local PALETTE = {
	Foundation = Color3.fromRGB(72, 64, 58),
	Floor = Color3.fromRGB(118, 86, 52),
	FloorTrim = Color3.fromRGB(86, 58, 34),
	Wall = Color3.fromRGB(236, 223, 196),
	WallTrim = Color3.fromRGB(92, 62, 38),
	PlasterDark = Color3.fromRGB(214, 198, 168),
	Post = Color3.fromRGB(74, 48, 28),
	Beam = Color3.fromRGB(96, 64, 38),
	Counter = Color3.fromRGB(110, 72, 40),
	CounterFront = Color3.fromRGB(92, 58, 32),
	CounterTop = Color3.fromRGB(168, 124, 78),
	Shelf = Color3.fromRGB(138, 96, 58),
	Roof = Color3.fromRGB(64, 48, 40),
	AwningRed = Color3.fromRGB(178, 36, 32),
	AwningCream = Color3.fromRGB(245, 236, 214),
	Metal = Color3.fromRGB(168, 172, 178),
	DarkMetal = Color3.fromRGB(58, 62, 68),
	Glass = Color3.fromRGB(186, 214, 220),
	Lamp = Color3.fromRGB(255, 214, 140),
	SignBoard = Color3.fromRGB(28, 22, 18),
	SignTrim = Color3.fromRGB(212, 168, 64),
	BuyRed = Color3.fromRGB(220, 32, 36),
	Crate = Color3.fromRGB(132, 92, 48),
	CrateBand = Color3.fromRGB(54, 42, 32),
	BottleGlass = Color3.fromRGB(210, 230, 200),
	Marmalade = Color3.fromRGB(232, 108, 18),
	MarmaladeDark = Color3.fromRGB(186, 72, 12),
	LidGold = Color3.fromRGB(198, 148, 52),
	LidTop = Color3.fromRGB(168, 122, 40),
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

local function wedge(parent, name, cframe, size, color, opts)
	opts = opts or {}
	local part = Instance.new("WedgePart")
	part.Name = name
	part.Size = size
	part.CFrame = cframe
	part.Color = color
	part.Material = opts.Material or Enum.Material.Plastic
	part.Parent = parent
	return finishPart(part, opts)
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

local function addBuyGui(part, face, textColor)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "BuyGui_" .. tostring(face)
	gui.Face = face
	gui.LightInfluence = 0.15
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 80
	gui.Parent = part

	local strokeFrame = Instance.new("Frame")
	strokeFrame.Name = "Border"
	strokeFrame.Size = UDim2.fromScale(1, 1)
	strokeFrame.BackgroundColor3 = PALETTE.SignTrim
	strokeFrame.BorderSizePixel = 0
	strokeFrame.Parent = gui

	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0.06, 0)
	pad.PaddingBottom = UDim.new(0.06, 0)
	pad.PaddingLeft = UDim.new(0.04, 0)
	pad.PaddingRight = UDim.new(0.04, 0)
	pad.Parent = strokeFrame

	local inner = Instance.new("Frame")
	inner.Name = "Inner"
	inner.Size = UDim2.fromScale(1, 1)
	inner.BackgroundColor3 = PALETTE.SignBoard
	inner.BorderSizePixel = 0
	inner.Parent = strokeFrame

	local label = Instance.new("TextLabel")
	label.Name = "BuyText"
	label.BackgroundTransparency = 1
	label.Size = UDim2.fromScale(1, 1)
	label.Font = Enum.Font.GothamBlack
	label.Text = "BUY"
	label.TextColor3 = textColor
	label.TextScaled = true
	label.Parent = inner

	local constraint = Instance.new("UITextSizeConstraint")
	constraint.MaxTextSize = 220
	constraint.Parent = label
end

local function addLabelGui(part, face, title, subtitle)
	local gui = Instance.new("SurfaceGui")
	gui.Name = "BottleLabel_" .. tostring(face)
	gui.Face = face
	gui.LightInfluence = 0.25
	gui.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	gui.PixelsPerStud = 90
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
	titleLabel.Font = Enum.Font.GothamBold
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

local function buildStructure(root)
	local folder = Instance.new("Folder")
	folder.Name = "Structure"
	folder.Parent = root

	aabb(folder, "Foundation", -8.6, 0.00, -6.6, 8.6, 0.28, 7.2, PALETTE.Foundation)
	aabb(folder, "Floor", -8.2, 0.28, -6.2, 8.2, 0.52, 6.4, PALETTE.Floor)
	aabb(folder, "FloorTrimFront", -8.2, 0.52, 6.15, 8.2, 0.72, 6.40, PALETTE.FloorTrim)
	aabb(folder, "FloorTrimBack", -8.2, 0.52, -6.20, 8.2, 0.72, -5.95, PALETTE.FloorTrim)
	aabb(folder, "FloorTrimLeft", -8.20, 0.52, -6.20, -7.95, 0.72, 6.40, PALETTE.FloorTrim)
	aabb(folder, "FloorTrimRight", 7.95, 0.52, -6.20, 8.20, 0.72, 6.40, PALETTE.FloorTrim)

	aabb(folder, "BackWall", -8.20, 0.52, -6.40, 8.20, 10.40, -6.00, PALETTE.Wall)
	aabb(folder, "BackWallWainscot", -8.00, 0.52, -6.00, 8.00, 2.40, -5.88, PALETTE.PlasterDark, { Studs = false, Material = Enum.Material.SmoothPlastic })

	aabb(folder, "LeftWallFront", -8.40, 0.52, 1.70, -8.00, 10.40, 6.40, PALETTE.Wall)
	aabb(folder, "LeftWallBack", -8.40, 0.52, -6.40, -8.00, 10.40, -1.70, PALETTE.Wall)
	aabb(folder, "LeftWallSill", -8.40, 0.52, -1.70, -8.00, 2.80, 1.70, PALETTE.Wall)
	aabb(folder, "LeftWallLintel", -8.40, 7.40, -1.70, -8.00, 10.40, 1.70, PALETTE.Wall)
	aabb(folder, "WindowSill", -8.55, 2.68, -1.82, -7.88, 2.92, 1.82, PALETTE.WallTrim)
	aabb(folder, "WindowHead", -8.55, 7.28, -1.82, -7.88, 7.52, 1.82, PALETTE.WallTrim)
	aabb(folder, "WindowJambLeft", -8.55, 2.68, -1.82, -7.88, 7.52, -1.58, PALETTE.WallTrim)
	aabb(folder, "WindowJambRight", -8.55, 2.68, 1.58, -7.88, 7.52, 1.82, PALETTE.WallTrim)
	aabb(folder, "WindowMullion", -8.28, 2.92, -0.08, -8.12, 7.28, 0.08, PALETTE.WallTrim)
	aabb(folder, "WindowGlassLeft", -8.22, 2.92, -1.58, -8.18, 7.28, -0.08, PALETTE.Glass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.45,
		Reflectance = 0.12,
		CanCollide = false,
	})
	aabb(folder, "WindowGlassRight", -8.22, 2.92, 0.08, -8.18, 7.28, 1.58, PALETTE.Glass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.45,
		Reflectance = 0.12,
		CanCollide = false,
	})

	aabb(folder, "RightWall", 8.00, 0.52, -6.40, 8.40, 10.40, 6.40, PALETTE.Wall)
	aabb(folder, "RightWallWainscot", 7.88, 0.52, -6.00, 8.00, 2.40, 6.00, PALETTE.PlasterDark, { Studs = false, Material = Enum.Material.SmoothPlastic })

	aabb(folder, "FrontBulkheadLeft", -8.20, 0.52, 6.00, -6.10, 3.20, 6.40, PALETTE.Wall)
	aabb(folder, "FrontBulkheadRight", 6.10, 0.52, 6.00, 8.20, 3.20, 6.40, PALETTE.Wall)

	local posts = {
		{ "PostFrontLeft", -7.85, 6.20 },
		{ "PostFrontRight", 7.85, 6.20 },
		{ "PostRearLeft", -7.85, -5.85 },
		{ "PostRearRight", 7.85, -5.85 },
	}
	for _, p in ipairs(posts) do
		aabb(folder, p[1], p[2] - 0.22, 0.52, p[3] - 0.22, p[2] + 0.22, 10.40, p[3] + 0.22, PALETTE.Post)
	end

	aabb(folder, "CornerTrimFL", -8.48, 0.52, 6.28, -8.12, 10.40, 6.52, PALETTE.WallTrim)
	aabb(folder, "CornerTrimFR", 8.12, 0.52, 6.28, 8.48, 10.40, 6.52, PALETTE.WallTrim)
	aabb(folder, "CornerTrimBL", -8.48, 0.52, -6.52, -8.12, 10.40, -6.16, PALETTE.WallTrim)
	aabb(folder, "CornerTrimBR", 8.12, 0.52, -6.52, 8.48, 10.40, -6.16, PALETTE.WallTrim)
end

local function buildCounter(root)
	local folder = Instance.new("Folder")
	folder.Name = "Counter"
	folder.Parent = root

	aabb(folder, "CounterBase", -6.10, 0.52, 4.10, 6.10, 2.90, 6.05, PALETTE.Counter)
	aabb(folder, "CounterFrontPanel", -6.10, 0.52, 6.05, 6.10, 2.90, 6.28, PALETTE.CounterFront)
	aabb(folder, "CounterKick", -5.90, 0.52, 4.10, 5.90, 0.78, 6.05, PALETTE.FloorTrim)
	aabb(folder, "CounterTop", -6.35, 2.90, 3.85, 6.35, 3.22, 6.45, PALETTE.CounterTop)
	aabb(folder, "CounterNose", -6.35, 2.78, 6.28, 6.35, 3.22, 6.55, PALETTE.CounterTop)
	aabb(folder, "CounterLeftReturn", -6.35, 0.52, 3.85, -5.95, 2.90, 6.28, PALETTE.Counter)
	aabb(folder, "CounterRightReturn", 5.95, 0.52, 3.85, 6.35, 2.90, 6.28, PALETTE.Counter)
	aabb(folder, "CashMat", 3.20, 3.22, 4.55, 5.40, 3.28, 5.85, Color3.fromRGB(42, 44, 48), { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "RegisterBody", 3.55, 3.28, 4.85, 5.05, 4.15, 5.70, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.Metal })
	aabb(folder, "RegisterScreen", 3.70, 4.15, 4.95, 4.90, 4.85, 5.15, Color3.fromRGB(80, 160, 120), { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "RegisterDrawer", 3.65, 3.35, 5.70, 4.95, 3.85, 5.92, PALETTE.Metal, { Studs = false, Material = Enum.Material.Metal })
end

local function buildRoof(root)
	local folder = Instance.new("Folder")
	folder.Name = "Roof"
	folder.Parent = root

	aabb(folder, "RoofDeck", -8.70, 10.40, -6.70, 8.70, 10.72, 6.70, PALETTE.Roof)
	aabb(folder, "RoofCap", -8.90, 10.72, -6.90, 8.90, 11.00, 4.40, Color3.fromRGB(52, 38, 32))
	aabb(folder, "FasciaFront", -8.70, 9.85, 6.70, 8.70, 10.72, 6.95, PALETTE.Beam)
	aabb(folder, "FasciaBack", -8.70, 9.85, -6.95, 8.70, 10.72, -6.70, PALETTE.Beam)
	aabb(folder, "BeamLeft", -8.05, 9.95, -6.40, -7.65, 10.40, 6.40, PALETTE.Beam)
	aabb(folder, "BeamRight", 7.65, 9.95, -6.40, 8.05, 10.40, 6.40, PALETTE.Beam)
	aabb(folder, "BeamMid", -0.18, 9.95, -6.40, 0.18, 10.40, 6.40, PALETTE.Beam)

	local awningRoot = CFrame.new(0, 9.35, 7.55) * CFrame.Angles(math.rad(-28), 0, 0)
	local stripeCount = 9
	local stripeDepth = 0.78
	for i = 1, stripeCount do
		local color = PALETTE.AwningCream
		if i % 2 == 1 then
			color = PALETTE.AwningRed
		end
		local zOff = (i - (stripeCount + 1) / 2) * stripeDepth
		box(
			folder,
			"AwningStripe_" .. i,
			awningRoot * CFrame.new(0, 0, zOff),
			Vector3.new(16.4, 0.18, stripeDepth - 0.04),
			color
		)
	end
	box(folder, "AwningFrontBar", awningRoot * CFrame.new(0, -0.12, 3.62), Vector3.new(16.6, 0.28, 0.22), PALETTE.Beam)
	box(folder, "AwningLeftArm", CFrame.new(-7.55, 8.15, 7.15) * CFrame.Angles(math.rad(38), 0, 0), Vector3.new(0.22, 0.22, 4.6), PALETTE.Post)
	box(folder, "AwningRightArm", CFrame.new(7.55, 8.15, 7.15) * CFrame.Angles(math.rad(38), 0, 0), Vector3.new(0.22, 0.22, 4.6), PALETTE.Post)

	cylinder(folder, "LampShade", 0.55, 1.35, Vector3.new(0, 9.55, 0.4), PALETTE.Lamp, { Studs = false, Material = Enum.Material.SmoothPlastic })
	cylinder(folder, "LampGlow", 0.28, 1.05, Vector3.new(0, 9.28, 0.4), Color3.fromRGB(255, 236, 180), {
		Studs = false,
		Material = Enum.Material.Neon,
		CanCollide = false,
	})
	aabb(folder, "LampStem", -0.06, 9.80, 0.34, 0.06, 10.40, 0.46, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.Metal })
end

local function buildInterior(root)
	local folder = Instance.new("Folder")
	folder.Name = "Interior"
	folder.Parent = root

	aabb(folder, "ShelfLow", -6.40, 2.55, -5.95, 6.40, 2.78, -4.55, PALETTE.Shelf)
	aabb(folder, "ShelfMid", -6.40, 5.05, -5.95, 6.40, 5.28, -4.55, PALETTE.Shelf)
	aabb(folder, "ShelfHigh", -6.40, 7.55, -5.95, 6.40, 7.78, -4.55, PALETTE.Shelf)
	aabb(folder, "ShelfBackBoard", -6.50, 2.40, -5.98, 6.50, 8.10, -5.78, PALETTE.WallTrim)

	local brackets = { -6.1, -3.0, 0.0, 3.0, 6.1 }
	for i, x in ipairs(brackets) do
		aabb(folder, "ShelfBracketLow_" .. i, x - 0.08, 2.00, -5.95, x + 0.08, 2.55, -4.70, PALETTE.Post)
		aabb(folder, "ShelfBracketMid_" .. i, x - 0.08, 4.50, -5.95, x + 0.08, 5.05, -4.70, PALETTE.Post)
		aabb(folder, "ShelfBracketHigh_" .. i, x - 0.08, 7.00, -5.95, x + 0.08, 7.55, -4.70, PALETTE.Post)
	end

	local jarColors = {
		Color3.fromRGB(196, 52, 48),
		Color3.fromRGB(232, 140, 36),
		Color3.fromRGB(88, 140, 64),
		Color3.fromRGB(176, 86, 42),
		Color3.fromRGB(212, 96, 28),
		Color3.fromRGB(148, 42, 38),
	}
	local function rowOfJars(prefix, y, z)
		for i = 1, 8 do
			local x = -5.4 + (i - 1) * 1.5
			local fill = jarColors[((i - 1) % #jarColors) + 1]
			cylinder(folder, prefix .. "_Glass_" .. i, 1.05, 0.62, Vector3.new(x, y + 0.52, z), PALETTE.BottleGlass, {
				Studs = false,
				Material = Enum.Material.Glass,
				Transparency = 0.35,
				Reflectance = 0.08,
			})
			cylinder(folder, prefix .. "_Fill_" .. i, 0.82, 0.48, Vector3.new(x, y + 0.42, z), fill, {
				Studs = false,
				Material = Enum.Material.SmoothPlastic,
				CanCollide = false,
			})
			cylinder(folder, prefix .. "_Lid_" .. i, 0.16, 0.50, Vector3.new(x, y + 1.10, z), PALETTE.LidGold, {
				Studs = false,
				Material = Enum.Material.Metal,
			})
		end
	end
	rowOfJars("JarLow", 2.78, -5.25)
	rowOfJars("JarMid", 5.28, -5.25)
	rowOfJars("JarHigh", 7.78, -5.25)

	aabb(folder, "Chalkboard", -4.20, 4.10, 5.95, -1.10, 6.20, 6.08, Color3.fromRGB(36, 44, 38), { Studs = false, Material = Enum.Material.SmoothPlastic })
	aabb(folder, "ChalkboardFrame", -4.35, 3.95, 5.92, -0.95, 6.35, 5.95, PALETTE.WallTrim)

	local chalkGui = Instance.new("SurfaceGui")
	chalkGui.Name = "MenuGui"
	chalkGui.Face = Enum.NormalId.Front
	chalkGui.LightInfluence = 0.2
	chalkGui.PixelsPerStud = 50
	chalkGui.Parent = folder.Chalkboard
	local menu = Instance.new("TextLabel")
	menu.Name = "MenuText"
	menu.BackgroundTransparency = 1
	menu.Size = UDim2.fromScale(1, 1)
	menu.Font = Enum.Font.Gotham
	menu.Text = "MARMALADE\n2 R$\nJAMS\n1 R$"
	menu.TextColor3 = Color3.fromRGB(236, 228, 200)
	menu.TextScaled = true
	menu.Parent = chalkGui
end

local function buildBuySign(root)
	local folder = Instance.new("Folder")
	folder.Name = "BuySign"
	folder.Parent = root

	aabb(folder, "SignBoard", -3.40, 7.35, 6.92, 3.40, 9.55, 7.22, PALETTE.SignBoard)
	aabb(folder, "SignTrimTop", -3.55, 9.55, 6.88, 3.55, 9.72, 7.26, PALETTE.SignTrim)
	aabb(folder, "SignTrimBottom", -3.55, 7.18, 6.88, 3.55, 7.35, 7.26, PALETTE.SignTrim)
	aabb(folder, "SignTrimLeft", -3.55, 7.18, 6.88, -3.40, 9.72, 7.26, PALETTE.SignTrim)
	aabb(folder, "SignTrimRight", 3.40, 7.18, 6.88, 3.55, 9.72, 7.26, PALETTE.SignTrim)
	aabb(folder, "SignBracketLeft", -3.10, 9.72, 6.55, -2.70, 10.55, 7.10, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.Metal })
	aabb(folder, "SignBracketRight", 2.70, 9.72, 6.55, 3.10, 10.55, 7.10, PALETTE.DarkMetal, { Studs = false, Material = Enum.Material.Metal })

	addBuyGui(folder.SignBoard, Enum.NormalId.Front, PALETTE.BuyRed)
	addBuyGui(folder.SignBoard, Enum.NormalId.Back, PALETTE.BuyRed)

	local letterY = 8.05
	local letterZ = 7.28
	local function letterBlock(name, x0, y0, x1, y1)
		aabb(folder, name, x0, y0, letterZ, x1, y1, letterZ + 0.16, PALETTE.BuyRed, { Studs = false, Material = Enum.Material.SmoothPlastic })
	end
	-- B
	letterBlock("LetterB_Stem", -2.55, letterY, -2.32, letterY + 1.15)
	letterBlock("LetterB_Top", -2.32, letterY + 0.95, -1.72, letterY + 1.15)
	letterBlock("LetterB_Mid", -2.32, letterY + 0.48, -1.82, letterY + 0.66)
	letterBlock("LetterB_Bot", -2.32, letterY, -1.72, letterY + 0.20)
	letterBlock("LetterB_UpperEnd", -1.72, letterY + 0.66, -1.55, letterY + 0.95)
	letterBlock("LetterB_LowerEnd", -1.72, letterY + 0.20, -1.55, letterY + 0.48)
	-- U
	letterBlock("LetterU_Left", -0.72, letterY + 0.22, -0.50, letterY + 1.15)
	letterBlock("LetterU_Right", 0.18, letterY + 0.22, 0.40, letterY + 1.15)
	letterBlock("LetterU_Bottom", -0.72, letterY, 0.40, letterY + 0.22)
	-- Y
	letterBlock("LetterY_Stem", 1.28, letterY, 1.50, letterY + 0.58)
	letterBlock("LetterY_LeftArm", 0.95, letterY + 0.58, 1.20, letterY + 1.15)
	letterBlock("LetterY_RightArm", 1.58, letterY + 0.58, 1.83, letterY + 1.15)
	letterBlock("LetterY_Join", 1.20, letterY + 0.50, 1.58, letterY + 0.70)
end

local function buildMarmaladeBottle(root)
	local folder = Instance.new("Folder")
	folder.Name = "MarmaladeBottle"
	folder.Parent = root

	local crateX, crateZ = 10.15, 2.10
	aabb(folder, "CrateFloor", crateX - 1.25, 0.00, crateZ - 1.15, crateX + 1.25, 0.16, crateZ + 1.15, PALETTE.Crate)
	aabb(folder, "CrateFront", crateX - 1.25, 0.16, crateZ + 1.00, crateX + 1.25, 1.55, crateZ + 1.18, PALETTE.Crate)
	aabb(folder, "CrateBack", crateX - 1.25, 0.16, crateZ - 1.18, crateX + 1.25, 1.55, crateZ - 1.00, PALETTE.Crate)
	aabb(folder, "CrateLeft", crateX - 1.25, 0.16, crateZ - 1.18, crateX - 1.07, 1.55, crateZ + 1.18, PALETTE.Crate)
	aabb(folder, "CrateRight", crateX + 1.07, 0.16, crateZ - 1.18, crateX + 1.25, 1.55, crateZ + 1.18, PALETTE.Crate)
	aabb(folder, "CrateSlat1", crateX - 1.20, 1.55, crateZ - 1.10, crateX + 1.20, 1.72, crateZ - 0.42, PALETTE.Crate)
	aabb(folder, "CrateSlat2", crateX - 1.20, 1.55, crateZ - 0.28, crateX + 1.20, 1.72, crateZ + 0.28, PALETTE.Crate)
	aabb(folder, "CrateSlat3", crateX - 1.20, 1.55, crateZ + 0.42, crateX + 1.20, 1.72, crateZ + 1.10, PALETTE.Crate)
	aabb(folder, "CrateBandFront", crateX - 1.28, 0.70, crateZ + 1.18, crateX + 1.28, 0.92, crateZ + 1.26, PALETTE.CrateBand)
	aabb(folder, "CrateBandBack", crateX - 1.28, 0.70, crateZ - 1.26, crateX + 1.28, 0.92, crateZ - 1.18, PALETTE.CrateBand)

	local bx, bz = crateX, crateZ
	local bottleBottom = 1.72
	cylinder(folder, "BottleBodyGlass", 2.85, 1.72, Vector3.new(bx, bottleBottom + 1.425, bz), PALETTE.BottleGlass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.42,
		Reflectance = 0.18,
	})
	cylinder(folder, "BottleFill", 2.45, 1.48, Vector3.new(bx, bottleBottom + 1.25, bz), PALETTE.Marmalade, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(folder, "PeelChunk_1", 0.22, 0.34, Vector3.new(bx + 0.28, bottleBottom + 1.55, bz + 0.18), PALETTE.MarmaladeDark, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(folder, "PeelChunk_2", 0.18, 0.28, Vector3.new(bx - 0.32, bottleBottom + 0.95, bz - 0.22), PALETTE.MarmaladeDark, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(folder, "PeelChunk_3", 0.16, 0.24, Vector3.new(bx + 0.12, bottleBottom + 1.95, bz - 0.30), Color3.fromRGB(248, 168, 48), {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(folder, "BottleShoulder", 0.42, 1.28, Vector3.new(bx, bottleBottom + 3.02, bz), PALETTE.BottleGlass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.38,
		Reflectance = 0.16,
	})
	cylinder(folder, "BottleNeck", 0.85, 0.62, Vector3.new(bx, bottleBottom + 3.55, bz), PALETTE.BottleGlass, {
		Studs = false,
		Material = Enum.Material.Glass,
		Transparency = 0.4,
		Reflectance = 0.16,
	})
	cylinder(folder, "BottleNeckFill", 0.35, 0.42, Vector3.new(bx, bottleBottom + 3.28, bz), PALETTE.Marmalade, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	cylinder(folder, "LidRing", 0.16, 0.78, Vector3.new(bx, bottleBottom + 4.02, bz), PALETTE.LidGold, {
		Studs = false,
		Material = Enum.Material.Metal,
	})
	cylinder(folder, "Lid", 0.38, 0.72, Vector3.new(bx, bottleBottom + 4.26, bz), PALETTE.LidTop, {
		Studs = false,
		Material = Enum.Material.Metal,
	})
	cylinder(folder, "LidCap", 0.10, 0.42, Vector3.new(bx, bottleBottom + 4.50, bz), PALETTE.LidGold, {
		Studs = false,
		Material = Enum.Material.Metal,
	})

	local label = box(
		folder,
		"BottleLabel",
		CFrame.new(bx, bottleBottom + 1.55, bz + 0.86) * CFrame.Angles(0, 0, 0),
		Vector3.new(1.15, 1.15, 0.04),
		PALETTE.Label,
		{ Studs = false, Material = Enum.Material.SmoothPlastic, CanCollide = false }
	)
	aabb(folder, "BottleLabelTrimTop", bx - 0.58, bottleBottom + 2.08, bz + 0.84, bx + 0.58, bottleBottom + 2.16, bz + 0.90, PALETTE.LabelTrim, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	aabb(folder, "BottleLabelTrimBottom", bx - 0.58, bottleBottom + 0.94, bz + 0.84, bx + 0.58, bottleBottom + 1.02, bz + 0.90, PALETTE.LabelTrim, {
		Studs = false,
		Material = Enum.Material.SmoothPlastic,
		CanCollide = false,
	})
	addLabelGui(label, Enum.NormalId.Front, "MARMALADE", "ORANGE")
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

	local pivotPart = box(shop, "Pivot", CFrame.new(0, 0.14, 0), Vector3.new(0.4, 0.28, 0.4), PALETTE.Foundation, { CanCollide = false })
	shop.PrimaryPart = pivotPart

	buildStructure(shop)
	buildCounter(shop)
	buildRoof(shop)
	buildInterior(shop)
	buildBuySign(shop)
	buildMarmaladeBottle(shop)

	shop.Parent = Workspace
	shop:PivotTo(CFrame.new(CONFIG.Position) * CFrame.Angles(0, math.rad(CONFIG.YawDegrees), 0))
	shop:SetAttribute("Use2022Studs", STUD_NAME ~= "")
	shop:SetAttribute("StudMaterialName", STUD_NAME)

	print("[RealisticShop] Built in Workspace. Studs: " .. (STUD_NAME ~= "" and STUD_NAME or "fallback Plastic"))
	return shop
end

build()
