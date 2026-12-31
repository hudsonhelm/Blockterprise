function turbolift:open/11
execute at @s run tp @s 16.5 43.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 11
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 11 - Trunk",color:"aqua"}
