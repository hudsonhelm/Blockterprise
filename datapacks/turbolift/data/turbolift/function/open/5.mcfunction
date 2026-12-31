setblock 18 19 -1 minecraft:air
setblock 18 20 -1 minecraft:air
execute positioned 18.5 19.5 -0.5 run kill @e[type=minecraft:item,distance=..1.2]
setblock 18 19 0 minecraft:air
setblock 18 20 0 minecraft:air
execute positioned 18.5 19.5 0.5 run kill @e[type=minecraft:item,distance=..1.2]
scoreboard players set $door_5 tl_timer 80
execute unless entity @e[type=minecraft:text_display,tag=tl_stop_5] run function turbolift:indicator/5
