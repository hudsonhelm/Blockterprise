setblock 80 51 -1 minecraft:air
setblock 80 52 -1 minecraft:air
execute positioned 80.5 51.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 80 51 0 minecraft:air
setblock 80 52 0 minecraft:air
execute positioned 80.5 51.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_16 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_16] run function turbolift:indicator/16
