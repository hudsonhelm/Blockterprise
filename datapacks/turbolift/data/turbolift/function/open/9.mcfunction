setblock 18 35 -1 minecraft:air
setblock 18 36 -1 minecraft:air
execute positioned 18.5 35.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 35 0 minecraft:air
setblock 18 36 0 minecraft:air
execute positioned 18.5 35.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_9 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_9] run function turbolift:indicator/9
