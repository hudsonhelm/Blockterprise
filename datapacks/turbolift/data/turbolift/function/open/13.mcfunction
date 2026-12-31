setblock 18 51 -1 minecraft:air
setblock 18 52 -1 minecraft:air
execute positioned 18.5 51.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 51 0 minecraft:air
setblock 18 52 0 minecraft:air
execute positioned 18.5 51.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_13 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_13] run function turbolift:indicator/13
