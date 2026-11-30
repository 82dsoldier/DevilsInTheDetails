Scriptname DevilsTowerDoor extends ObjectReference
{The 34-foot tower's door (DESIGN.md, "The 34-foot tower"; the author, 2026-11-27). Nate stands in
the door, yells out his name and roster number, and jumps; the harness catches him and he rides
the cable down to the berm.

Nate stands on Platform, an invisible floor in the doorway whose collision is keyframed, so it
slides and carries him (a fixed body only jumps to the end of a TranslateTo and leaves him
behind: tested 2026-11-30). One use of the door ("Jump", in power armor, standing on it): he
yells, and goes. The door's slab (this) is disabled; the platform drops out of the door past
Caught, jerks back up to it as the harness catches him, then slides down the cable to End on the
berm. His movement is off from the yell to the berm, so he can't walk off it. Then it goes back
up for the next man.

Goes on the DevilsTowerDoorExit activator (an invisible slab across the doorway).}

ObjectReference Property Platform Auto Const Mandatory
{DevilsTowerRide: the moving floor.}

ObjectReference Property StartMarker Auto Const Mandatory
ObjectReference Property CaughtMarker Auto Const Mandatory
ObjectReference Property EndMarker Auto Const Mandatory

Message Property YellMessage Auto Const Mandatory
{DevilsTowerYell: his name (the Player alias) and his roster number, yelled.}

ReferenceAlias Property PlayerAlias Auto Const Mandatory
{DevilsJumpSchoolTalk's Player alias, for the message's name: filled here, since an alias added
to a quest that's already running stays empty.}

float Property DropSpeed = 900.0 Auto Const
{Units a second, the drop out of the door (a man falls about that fast after 3 m).}
float Property Overshoot = 35.0 Auto Const
{Units he drops past Caught before the harness jerks him back up.}
float Property JerkSpeed = 250.0 Auto Const
float Property RideSpeed = 420.0 Auto Const
{Units a second down the cable (6 m/s).}
float Property YellSeconds = 2.0 Auto Const
{From the yell to the jump.}

int doorState = 0                       ; 0 waiting, 1 jumping
InputEnableLayer controls

Event OnActivate(ObjectReference akActionRef)
	Actor player = Game.GetPlayer()
	If akActionRef != player || doorState != 0
		Return
	EndIf
	If !player.IsInPowerArmor()
		Debug.Notification("Sergeant Airborne (below): Where's your rig, recruit? Nobody goes off my tower in his pajamas!")
	ElseIf player.GetDistance(Platform) > 70.0
		Debug.Notification("Sergeant Airborne (below): Stand IN the door, recruit!")
	Else
		Jump(player)
	EndIf
EndEvent

Function Jump(Actor player)
	doorState = 1
	controls = InputEnableLayer.Create()
	controls.EnableMovement(false)
	PlayerAlias.ForceRefTo(player)
	YellMessage.Show()
	Utility.Wait(YellSeconds)

	Disable()
	float a = Platform.GetAngleZ()
	float cx = CaughtMarker.GetPositionX()
	float cy = CaughtMarker.GetPositionY()
	float cz = CaughtMarker.GetPositionZ()
	float fall = StartMarker.GetDistance(CaughtMarker) + Overshoot
	Platform.TranslateTo(cx, cy, cz - Overshoot, 0.0, 0.0, a, DropSpeed)
	Utility.Wait(fall / DropSpeed + 0.05)
	Platform.TranslateTo(cx, cy, cz, 0.0, 0.0, a, JerkSpeed)
	Utility.Wait(Overshoot / JerkSpeed + 0.15)
	Platform.TranslateTo(EndMarker.GetPositionX(), EndMarker.GetPositionY(), EndMarker.GetPositionZ(), 0.0, 0.0, a, RideSpeed)
	Utility.Wait(CaughtMarker.GetDistance(EndMarker) / RideSpeed + 0.3)

	controls.EnableMovement(true)
	controls.Delete()
	controls = None
	Debug.Notification("Sergeant Airborne (on the berm): Feet and knees together! Let go, recruit, you're on the ground!")
	Utility.Wait(3.0)
	While player.GetDistance(Platform) < 120.0
		Utility.Wait(1.0)                ; until he's off it
	EndWhile
	Platform.StopTranslation()
	Platform.MoveTo(StartMarker)
	Enable()
	doorState = 0
EndFunction
