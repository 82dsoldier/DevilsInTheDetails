Scriptname DevilsJetRun extends Actor
{Skeeter's night walk ("The Leak"), the red herring: at 23:00 he sneaks out to the north fence,
which looks like signalling. It's a Jet buy: a dealer waits on the other side while he's there,
and is gone after.}

Package Property FencePackage Auto Const Mandatory
ObjectReference Property Dealer Auto Const Mandatory

Event OnPackageStart(Package akNewPackage)
	If akNewPackage == FencePackage
		Dealer.Enable()
		Debug.Trace("DevilsJetRun: Skeeter's off to the fence")
	EndIf
EndEvent

Event OnPackageEnd(Package akOldPackage)
	If akOldPackage == FencePackage
		Dealer.Disable()
	EndIf
EndEvent
