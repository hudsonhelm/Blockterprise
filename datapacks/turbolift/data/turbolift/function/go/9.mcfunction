function turbolift:open/9
execute at @s run tp @s 16.5 35.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 9
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 34 - Trunk",color:"aqua"}
