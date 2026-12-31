function turbolift:open/10
execute at @s run tp @s 16.5 39.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 10
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 38 - Trunk",color:"aqua"}
