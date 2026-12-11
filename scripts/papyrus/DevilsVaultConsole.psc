Scriptname DevilsVaultConsole extends ObjectReference
{The Hanscom vault's door console, outside the gear door: plug in the Pip-Boy, press the button, and
the door rolls. As vanilla's VaultDoorConsoleScript (Vault 114's console), but it opens the door
itself instead of setting a quest stage, and keeps it open when the cell loads again.}

ObjectReference Property PlugIn Auto Const Mandatory
{The furniture the player stands in to plug in (vanilla NPCVaultConsoleActivate).}

ObjectReference Property GearDoor Auto Const Mandatory

ObjectReference Property DoorCollision Auto Const
{A collision box across the closed door's opening (vanilla's door doesn't block by itself).}

Sound Property Klaxon Auto Const
{OBJKlaxon2DLP, while the door rolls.}

Bool Property Opened = False Auto Hidden
InputEnableLayer Layer
Int KlaxonID

Event OnCellAttach()
	If Opened
		GearDoor.PlayAnimation("Stage2")
		If DoorCollision
			DoorCollision.Disable()
		EndIf
	EndIf
EndEvent

Event OnActivate(ObjectReference akActionRef)
	Actor player = Game.GetPlayer()
	If akActionRef != player || Opened
		Return
	EndIf
	If player.IsInCombat() || player.IsInPowerArmor()
		; no Pip-Boy plug-in in power armor or a fight: straight to the button
		BlockActivation(True, True)
		PlayAnimation("Stage2")
		Utility.Wait(2.0)
		PlayAnimation("Stage3")
		OpenDoor()
	ElseIf player.GetSitState() == 0
		Layer = InputEnableLayer.Create()
		Layer.EnableVATS(False)
		BlockActivation(True, True)
		PlugIn.Activate(player)
		RegisterForAnimationEvent(player, "On")
		RegisterForAnimationEvent(player, "Play01")
		RegisterForAnimationEvent(Self, "stage4")
		RegisterForRemoteEvent(player, "OnGetUp")
	EndIf
EndEvent

Event OnAnimationEvent(ObjectReference akSource, string asEventName)
	Actor player = Game.GetPlayer()
	If akSource == player && asEventName == "On"
		UnregisterForAnimationEvent(player, "On")
		PlayAnimation("Stage2")             ; the glass flips open
		Game.ShowPipboyPlugin()
	ElseIf akSource == player && asEventName == "Play01"
		UnregisterForAnimationEvent(player, "Play01")
		PlayAnimation("Stage3")             ; the button goes down
	ElseIf akSource == Self && asEventName == "stage4"
		UnregisterForAnimationEvent(Self, "stage4")
		UnregisterForRemoteEvent(player, "OnGetUp")
		ReleaseControls()
		OpenDoor()
	ElseIf akSource == GearDoor && asEventName == "KlaxonStop"
		UnregisterForAnimationEvent(GearDoor, "KlaxonStop")
		Sound.StopInstance(KlaxonID)
	EndIf
EndEvent

Event Actor.OnGetUp(Actor akSender, ObjectReference akFurniture)
	; knocked out of the plug-in before the button: start again
	If akFurniture == PlugIn && !Opened
		ReleaseControls()
		BlockActivation(False, False)
		UnregisterForAllEvents()
	EndIf
EndEvent

Function ReleaseControls()
	If Layer
		Layer.EnableVATS(True)
		Layer = None
	EndIf
EndFunction

Function OpenDoor()
	Opened = True
	If Klaxon
		KlaxonID = Klaxon.Play(GearDoor)
		RegisterForAnimationEvent(GearDoor, "KlaxonStop")
	EndIf
	GearDoor.PlayAnimation("Stage2")
	If DoorCollision
		DoorCollision.Disable()
	EndIf
EndFunction
