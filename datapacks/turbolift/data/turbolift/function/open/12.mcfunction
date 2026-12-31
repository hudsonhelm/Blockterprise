setblock 18 47 -1 minecraft:air
setblock 18 48 -1 minecraft:air
execute positioned 18.5 47.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 47 0 minecraft:air
setblock 18 48 0 minecraft:air
execute positioned 18.5 47.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_12 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_12] run function turbolift:indicator/12
