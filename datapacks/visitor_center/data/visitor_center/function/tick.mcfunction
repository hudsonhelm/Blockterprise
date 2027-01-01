execute if score $boot vc_boot matches 1.. run scoreboard players remove $boot vc_boot 1
execute if score $boot vc_boot matches 0 run function visitor_center:boot
scoreboard players add @a vc_cd 0
scoreboard players add @a vc_leave 0
scoreboard players add @a vc_seen 0
execute as @a[tag=!vc_ready] run function visitor_center:join
execute as @a[tag=vc_ready] unless score @s vc_leave = @s vc_seen run function visitor_center:relog
execute as @a[scores={vc_cd=1..}] run scoreboard players remove @s vc_cd 1
function visitor_center:tick_button
