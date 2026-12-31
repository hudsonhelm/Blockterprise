setblock 18 39 -1 minecraft:air
setblock 18 40 -1 minecraft:air
execute positioned 18.5 39.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 39 0 minecraft:air
setblock 18 40 0 minecraft:air
execute positioned 18.5 39.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_10 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_10] run function turbolift:indicator/10
