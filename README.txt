KURIER for Forza Horizon 6
Unofficial fan project, not affiliated with Microsoft or Playground Games.
Deutsche Anleitung: LIESMICH.txt

GETTING STARTED
1. In Forza: Settings, HUD and Gameplay, Data Out ON,
   IP 127.0.0.1, port 5607.
2. Start Kurier.exe. Its icon appears at the bottom right next to the clock.
3. Drive off in Forza. The HUD appears by itself.

Windows shows a warning on first start because the program has no paid
signature: "More info", then "Run anyway".

LANGUAGE
Kurier follows your Windows language. Change it in the menu under Settings,
Display, Language: English, Deutsch, Español, Français, Português.

KEYS WHILE DRIVING (change them under Settings, Controls)
F7            open quick menu, back
Page up/down  select
F5            confirm
Insert        menu
F3            HUD off and on
F10           quit Kurier

KEYS IN THE MENU
Arrow keys    select and change values
Enter         open, buy
Esc           back, close at the end
Page up/down  next tab
Everything works with the mouse too, right click goes back.

HOW IT WORKS
Starter car    You begin with a car up to PI 100, for example VW Beetle 1963,
               BMW Isetta or Wuling Mini EV. Get in, choose a trait, go.
Licences       Cars, Licences. Ten levels: PI 100, 200 and so on up to 999. Each
               costs money and needs a level, but raises your pay. The time for
               a job depends on the PI of your car.
Jobs           F7, Job board. Drive to the destination and stop. Up to three
               stars: arrive on time and don't hit anything. Corners cost
               nothing, only longer slides do: 15 % of the pay at most. Cakes,
               patients and the like also dislike very hard cornering.
Navigation     Kurier knows the roads of the whole map. The arrow on the left
               shows the next junction, the hint is below it. "Please turn
               around" means you are driving the wrong way.
Police         From 30 km/h above the camera limit. First get a lead of 700 m,
               then brake and stay below 100 km/h or leave the region.
Night shift    F7, only when it is dark in the game. Kurier detects this from
               the sky after about a minute of driving. If that fails: Settings,
               Game, set "Detect night" to "By hand".
Taxi shift     F7. The passenger's wish decides the tip.
Black market   Shop, Black market. Buy cheap, sell elsewhere.
Loan           Shop, Loan. 25 % of every delivery pays it back.
Employees      My courier, Company. One helper from level 6, five with your own
               company.
Your car       Cars, My car. Kurier measures class, PI and records while you
               drive. After an upgrade with a different PI it measures again.
Collection     Cars, Collection. Click a car to rename it.
Convoy         F7, alone with a truck or with friends within 300 m.
Robber hunt    F7, Friends. You deliver, the others have to catch you.
AutoDrive      Works on jobs too. You get half the pay for the time it drives.
Damage         Broken brakes: handbrake only. Empty tank: coast to a stop. Flat
               tyre: 50 km/h at most. Otherwise you lose pay and after 10
               seconds the job.
Tow truck      F7, stop, wait 15 seconds. Then set the waypoint to the garage on
               the Forza map and start AutoDrive with C, then 2 (controller:
               D-pad down, then left).

LOOKS
Settings, Design: Light, Dark, Glass or your own colours. Under Display you set
the size and opacity of the HUD and where the job card sits.

REALLY SLOW THE CAR DOWN (off by default)
Settings, Game. When something is broken, Kurier taps the brake key in Forza. The
brake has to be on S on the keyboard, otherwise change it under Controls. Nothing
happens in races. Not approved by Forza, use at your own risk.

DISCORD STATUS
If Discord is running, it shows your region, your job and your car, for example
"Discovering Hokubu". Room codes are never shown. Turn it off under Settings,
Display, Discord status.

WHAT KURIER DOES NOT DO
It does not change game files, read memory or modify the game. It reads the data
that Forza itself sends through Data Out. Every few seconds it also measures how
bright two small spots at the top of the picture are (day or night). "By hand"
turns that off. Only the "Glass" design takes a small, blurred picture of the
screen as a background when the menu opens. Both stay in memory, nothing is saved
or sent.

MULTIPLAYER OVER THE INTERNET (beta)
Only when you open or join a room. All players connect to a relay, by default the
free public test server test.mosquitto.org, so friends never see your IP address.
The data is encrypted with the room code: name, title, level, money, position and preset
messages. Everyone with the code can see your position in the game. The test
server comes without any guarantee and can be unavailable.

YOUR DATA
Right click the icon, "Open data folder". It holds your progress, daily copies in
the folder "sicherung" and, if something goes wrong, kurier_fehler.txt.
Right click the icon, "What's new?" shows what has changed.
Start over: Settings, Game, "Restart career". The old progress stays in the folder
"alter_stand".
Remove: quit Kurier, delete the program folder and the data folder.
