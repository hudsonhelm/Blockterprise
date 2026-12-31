setblock 18 23 -1 minecraft:air
setblock 18 24 -1 minecraft:air
execute positioned 18.5 23.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 23 0 minecraft:air
setblock 18 24 0 minecraft:air
execute positioned 18.5 23.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_6 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_6] run function turbolift:indicator/6
