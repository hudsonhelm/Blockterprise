setblock 18 43 -1 minecraft:air
setblock 18 44 -1 minecraft:air
execute positioned 18.5 43.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 43 0 minecraft:air
setblock 18 44 0 minecraft:air
execute positioned 18.5 43.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_11 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_11] run function turbolift:indicator/11
