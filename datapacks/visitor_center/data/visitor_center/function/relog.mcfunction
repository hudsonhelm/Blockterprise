scoreboard players add @s vc_leave 0
scoreboard players add @s vc_seen 0
scoreboard players operation @s vc_seen = @s vc_leave
function visitor_center:reset_player
execute if entity @s[type=minecraft:player] run title @s actionbar {text:"Visitor center transporter reset",color:"aqua"}
