AutoEco: AI-Powered Waste Sorting Arm

A low-cost robotic system that sorts waste automatically: a robotic arm uses a camera and AI to recognize items and place them in the right bin (plastic, paper, or metal).

🚧 Work in progress. See the Roadmap for progress.

How It Works
Camera -> Raspberry Pi (YOLO detects the item) -> Arduino Uno -> robotic arm -> correct bin
The camera captures the waste items and the Raspberry Pi identifies each one using a YOLO model.
The arm picks the item with a vacuum gripper and drops it in the matching bin.
A metal sensor double-checks metal items, and ultrasonic sensors track how full each bin is.
A simple web dashboard shows sorting counts and bin levels.
Main Parts
Raspberry Pi 5 and USB webcam
4-DOF robotic arm (MG996R servos), Arduino Uno, PCA9685 driver
Vacuum pump with suction cup
Inductive metal sensor and 3 ultrasonic sensors
Repository Structure
├── hardware/        wiring, designs, photos
├── software/
│   ├── vision/      YOLO detection
│   ├── arm_control/ arm movement and serial communication
│   └── dashboard/   web dashboard
├── arduino/
│   └── arm/         Arduino Uno code
├── docs/            images and diagrams
└── dataset/         dataset links
Roadmap
[ ] Build the arm and test servos
[ ] Gripper, bins, and sensors
[ ] Collect data and train the model
[ ] Camera calibration and pick-and-place
[ ] Full integration
[ ] Dashboard and final demo
Team

Team Leader: Mohamed Ahmed Mohamed Mawafy

Members (GitHub):

@abdulrahmansabry41-code · @ahmedhossamelhadad-ship-it · @AhmedSamir148 · @ahmoda7 · @ali-gaafar-99 · @aliarafat034-coder · @azabbadr432-debug · @badrmohamed80090-sketch · @belalashry79-dot · @elgobarymohamed04-jpg · @eo369638-collab · @hadyayman1213-boop · @hanyasmaylrjb-arch · @hsswd112-boop · @ibrahimsalem30 · @KMHob-allah · @M0NZ-ER · @maged-abu-amer · @medo-ouf-95 · @medomof7521-tech · @MohamedAbdallah445 · @mohamedabdalmeged · @mohamedsalah20elmo-arch · @muawiyafathy2137-boop · @tarqjlal97-ship-it · @tifaanous29-oss · @yassenhassan234-bot · @kareem-elganainy .@abrahymalsydnsr68-maker
