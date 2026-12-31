setblock 18 27 -1 minecraft:iron_door[facing=east,half=lower,hinge=left,open=true,powered=false]
setblock 18 28 -1 minecraft:iron_door[facing=east,half=upper,hinge=left,open=true,powered=false]
setblock 18 27 0 minecraft:iron_door[facing=east,half=lower,hinge=right,open=true,powered=false]
setblock 18 28 0 minecraft:iron_door[facing=east,half=upper,hinge=right,open=true,powered=false]
scoreboard players set $door_7 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_7] run function turbolift:indicator/7
