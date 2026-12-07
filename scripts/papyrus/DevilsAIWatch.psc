Scriptname DevilsAIWatch extends Actor
{Debugging (2026-12-07): logs which package this actor is running, every 10 seconds while he's
loaded and at every change, with the hour. The recruits and Brannock wouldn't leave the line at
night. Take it off once that's understood.}

GlobalVariable Property GameHour Auto Const Mandatory

Event OnInit()
	Report("attached")
	StartTimer(10.0)
EndEvent

Event OnLoad()
	Report("loaded")
	StartTimer(10.0)
EndEvent

Event OnUnload()
	CancelTimer()
EndEvent

Event OnTimer(int aiTimerID)
	Report("tick")
	If Is3DLoaded()
		StartTimer(10.0)
	EndIf
EndEvent

Event OnPackageStart(Package akNewPackage)
	Report("start " + akNewPackage)
EndEvent

Event OnPackageEnd(Package akOldPackage)
	Report("end " + akOldPackage)
EndEvent

Function Report(string what)
	Debug.Trace("DevilsAIWatch: " + GetDisplayName() + " " + what + "; running " + GetCurrentPackage() + " at " + GameHour.GetValue() + ", AI " + IsAIEnabled() + ", in scene " + GetCurrentScene())
EndFunction
