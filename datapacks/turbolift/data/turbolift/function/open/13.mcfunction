setblock 18 51 -1 minecraft:iron_door[facing=east,half=lower,hinge=left,open=true,powered=false]
setblock 18 52 -1 minecraft:iron_door[facing=east,half=upper,hinge=left,open=true,powered=false]
setblock 18 51 0 minecraft:iron_door[facing=east,half=lower,hinge=right,open=true,powered=false]
setblock 18 52 0 minecraft:iron_door[facing=east,half=upper,hinge=right,open=true,powered=false]
scoreboard players set $door_13 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_13] run function turbolift:indicator/13
