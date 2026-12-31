setblock 80 51 -1 minecraft:iron_door[facing=east,half=lower,hinge=left,open=true,powered=false]
setblock 80 52 -1 minecraft:iron_door[facing=east,half=upper,hinge=left,open=true,powered=false]
setblock 80 51 0 minecraft:iron_door[facing=east,half=lower,hinge=right,open=true,powered=false]
setblock 80 52 0 minecraft:iron_door[facing=east,half=upper,hinge=right,open=true,powered=false]
scoreboard players set $door_16 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_16] run function turbolift:indicator/16
