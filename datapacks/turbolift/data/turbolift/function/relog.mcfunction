scoreboard players add @s tl_leave 0
scoreboard players add @s tl_seen 0
scoreboard players operation @s tl_seen = @s tl_leave
function turbolift:reset_player
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Turbolift reset",color:"aqua"}
