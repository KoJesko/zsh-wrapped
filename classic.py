# The original static printer. Run it with:  python3 wrapped.py --classic
# Edit this file like a config: reorder, remove, or recolor the modules.
from modules import *
from experiments import system_pkgs, aur_pkgs

setheadercolor("teal")
clear()
printtotal("lime")
firstcommand("green", "purple")
topcmds(12,"green","magenta")
mostargs("cd", 5, "yellow")
mostargs("tree", 5, "red")
mostargs("python3", 12, "green")
percentage("python3","green")
percentage("cd","blue")
top_pings(5, "green", False)
hourly("green", "purple")
byweekday("purple", "blue")
hourchart("green", "purple")
daychart("green", "yellow")
system_pkgs("blue")
aur_pkgs("yay", "purple")
reset()