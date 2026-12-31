setblock 80 55 -1 minecraft:iron_door[facing=east,half=lower,hinge=left,open=true,powered=false]
setblock 80 56 -1 minecraft:iron_door[facing=east,half=upper,hinge=left,open=true,powered=false]
setblock 80 55 0 minecraft:iron_door[facing=east,half=lower,hinge=right,open=true,powered=false]
setblock 80 56 0 minecraft:iron_door[facing=east,half=upper,hinge=right,open=true,powered=false]
scoreboard players set $door_17 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_17] run function turbolift:indicator/17
