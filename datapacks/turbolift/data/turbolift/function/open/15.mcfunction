setblock 80 47 -1 minecraft:air
setblock 80 48 -1 minecraft:air
execute positioned 80.5 47.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 80 47 0 minecraft:air
setblock 80 48 0 minecraft:air
execute positioned 80.5 47.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_15 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_15] run function turbolift:indicator/15
