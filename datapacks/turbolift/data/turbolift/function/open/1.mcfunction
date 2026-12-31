setblock 18 3 -1 minecraft:air
setblock 18 4 -1 minecraft:air
execute positioned 18.5 3.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 3 0 minecraft:air
setblock 18 4 0 minecraft:air
execute positioned 18.5 3.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_1 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_1] run function turbolift:indicator/1
