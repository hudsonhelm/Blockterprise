function turbolift:open/18
execute at @s run tp @s 81.5 59.0 -0.5 ~ ~
scoreboard players set @s tl_cd 20
scoreboard players set @s tl_stop 18
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Deck 15 - Saucer",color:"aqua"}
