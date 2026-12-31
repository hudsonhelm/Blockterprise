setblock 18 27 -1 minecraft:air
setblock 18 28 -1 minecraft:air
execute positioned 18.5 27.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 27 0 minecraft:air
setblock 18 28 0 minecraft:air
execute positioned 18.5 27.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_7 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_7] run function turbolift:indicator/7
