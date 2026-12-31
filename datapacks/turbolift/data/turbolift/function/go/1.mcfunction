function turbolift:open/1
execute at @s run tp @s 16.5 3.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 1
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 2 - Trunk",color:"aqua"}
