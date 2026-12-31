setblock 80 63 -1 minecraft:air
setblock 80 64 -1 minecraft:air
execute positioned 80.5 63.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 80 63 0 minecraft:air
setblock 80 64 0 minecraft:air
execute positioned 80.5 63.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_19 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_19] run function turbolift:indicator/19
