setblock 80 55 -1 minecraft:air
setblock 80 56 -1 minecraft:air
execute positioned 80.5 55.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 80 55 0 minecraft:air
setblock 80 56 0 minecraft:air
execute positioned 80.5 55.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_17 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_17] run function turbolift:indicator/17
