Scriptname DevilsTowerDoor extends ObjectReference
{The 34-foot tower's door (DESIGN.md, "The 34-foot tower"; the author, 2026-11-27). Nate stands in
the door, yells out his name and roster number, and jumps; the harness catches him and he rides
the cable down to the berm.

A first try at the ride: Nate stands on Platform, an invisible floor in the doorway. Using the
door (in power armor, standing on it) has him yell; using it again, he goes: the door's slab
(this) is disabled, and the platform drops DROP out of the door to Caught, then slides down the
cable to End on the berm, carrying him as a vanilla elevator carries the player. Then it goes
back up for the next man.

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
float Property RideSpeed = 420.0 Auto Const
{Units a second down the cable (6 m/s).}

int doorState = 0                       ; 0 waiting, 1 yelled, 2 riding

Event OnActivate(ObjectReference akActionRef)
	Actor player = Game.GetPlayer()
	If akActionRef != player || doorState == 2
		Return
	EndIf
	If !player.IsInPowerArmor()
		Debug.Notification("Sergeant Airborne (below): Where's your rig, recruit? Nobody goes off my tower in his pajamas!")
	ElseIf player.GetDistance(Platform) > 70.0
		Debug.Notification("Sergeant Airborne (below): Stand IN the door, recruit!")
	ElseIf doorState == 0
		doorState = 1
		PlayerAlias.ForceRefTo(player)
		YellMessage.Show()
	Else
		Ride(player)
	EndIf
EndEvent

Function Ride(Actor player)
	doorState = 2
	Disable()
	float a = Platform.GetAngleZ()
	Platform.TranslateTo(CaughtMarker.GetPositionX(), CaughtMarker.GetPositionY(), CaughtMarker.GetPositionZ(), 0.0, 0.0, a, DropSpeed)
	Utility.Wait(0.6)
	Platform.TranslateTo(EndMarker.GetPositionX(), EndMarker.GetPositionY(), EndMarker.GetPositionZ(), 0.0, 0.0, a, RideSpeed)
	float d = CaughtMarker.GetDistance(EndMarker)
	Utility.Wait(d / RideSpeed + 0.5)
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
