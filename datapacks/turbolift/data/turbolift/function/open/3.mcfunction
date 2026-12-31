setblock 18 11 -1 minecraft:air
setblock 18 12 -1 minecraft:air
execute positioned 18.5 11.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 11 0 minecraft:air
setblock 18 12 0 minecraft:air
execute positioned 18.5 11.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_3 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_3] run function turbolift:indicator/3
