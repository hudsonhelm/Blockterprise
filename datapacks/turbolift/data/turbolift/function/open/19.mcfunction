setblock 80 63 -1 minecraft:iron_door[facing=east,half=lower,hinge=left,open=true,powered=false]
setblock 80 64 -1 minecraft:iron_door[facing=east,half=upper,hinge=left,open=true,powered=false]
setblock 80 63 0 minecraft:iron_door[facing=east,half=lower,hinge=right,open=true,powered=false]
setblock 80 64 0 minecraft:iron_door[facing=east,half=upper,hinge=right,open=true,powered=false]
scoreboard players set $door_19 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_19] run function turbolift:indicator/19
