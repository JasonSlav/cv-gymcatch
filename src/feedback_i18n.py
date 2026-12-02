"""Terjemahan pesan feedback rule-based ke bahasa Inggris (lapisan web).

Registry gerakan menyimpan pesan dalam Bahasa Indonesia dan tidak diubah.
Modul ini memetakan teks tersebut ke Inggris untuk tampilan bilingual.
Kunci harus sama persis dengan pesan di `src/movements/*.py`.
"""

from __future__ import annotations

FEEDBACK_EN: dict[str, str] = {
    "Amplitudo YTW kurang. Angkat lengan lebih tinggi.":
        "YTW amplitude is too small. Raise your arms higher.",
    "Amplitudo YTW sudah sangat baik.":
        "YTW amplitude is excellent.",
    "Amplitudo curl kurang. Tekuk siku lebih dalam.":
        "Curl amplitude is too small. Bend your elbows more.",
    "Amplitudo curl sudah sangat baik.":
        "Curl amplitude is excellent.",
    "Amplitudo gerakan kurang. Rentangkan lengan lebih jauh.":
        "Movement amplitude is too small. Extend your arms further.",
    "Amplitudo reverse snow angel sudah sangat baik.":
        "Reverse snow angel amplitude is excellent.",
    "Amplitudo superman sudah sangat baik.":
        "Superman amplitude is excellent.",
    "Amplitudo tap bahu sudah sangat baik.":
        "Shoulder tap amplitude is excellent.",
    "Angkat dada & kaki lebih tinggi saat back extension.":
        "Lift your chest and legs higher during the back extension.",
    "Angkat dada & kaki lebih tinggi saat superman.":
        "Lift your chest and legs higher during the superman.",
    "Extensi pinggul kurang. Angkat kaki setinggi torso.":
        "Hip extension is insufficient. Lift your legs to torso height.",
    "Extensi pinggul sudah sangat baik.":
        "Hip extension is excellent.",
    "Gerakan YTW kurang konsisten. Jaga tempo angkat-turun lengan.":
        "YTW movement is inconsistent. Keep a steady arm raise-and-lower tempo.",
    "Gerakan arm circle kurang konsisten. Jaga tempo putaran.":
        "Arm circle movement is inconsistent. Keep a steady rotation tempo.",
    "Gerakan back extension kurang konsisten. Jaga tempo angkat & turun terkontrol.":
        "Back extension movement is inconsistent. Keep the lift and lower tempo controlled.",
    "Gerakan bicycle kurang konsisten. Jaga tempo pedal & putaran torso.":
        "Bicycle movement is inconsistent. Keep a steady pedaling and torso rotation tempo.",
    "Gerakan bird dog kurang konsisten. Jaga tempo angkat-turun dan posisi torso.":
        "Bird dog movement is inconsistent. Keep a steady lift-lower tempo and stable torso.",
    "Gerakan calf raise kurang konsisten. Jaga tempo naik-turun tumit.":
        "Calf raise movement is inconsistent. Keep a steady heel up-down tempo.",
    "Gerakan calf raise step kurang konsisten. Jaga tempo naik-turun tumit.":
        "Calf raise step movement is inconsistent. Keep a steady heel up-down tempo.",
    "Gerakan crunch kurang konsisten. Jaga tempo angkat & turun terkontrol.":
        "Crunch movement is inconsistent. Keep the lift and lower tempo controlled.",
    "Gerakan curl kurang konsisten. Jaga tempo tekul-embangkan tetap terkontrol.":
        "Curl movement is inconsistent. Keep a controlled bend-and-extend tempo.",
    "Gerakan decline push-up kurang konsisten. Jaga tempo turun-naik.":
        "Decline push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan donkey kick kurang konsisten. Jaga tempo angkat-turun kaki.":
        "Donkey kick movement is inconsistent. Keep a steady leg lift-and-lower tempo.",
    "Gerakan glute bridge kurang konsisten. Jaga tempo naik-turun pinggul.":
        "Glute bridge movement is inconsistent. Keep a steady hip up-down tempo.",
    "Gerakan incline push-up kurang konsisten. Jaga tempo turun-naik.":
        "Incline push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan jump squat kurang konsisten. Jaga tempo lompatan.":
        "Jump squat movement is inconsistent. Keep a steady jump tempo.",
    "Gerakan kurang konsisten. Jaga lengan tetap dekat lantai sepanjang lintasan.":
        "Movement is inconsistent. Keep your arms close to the floor throughout.",
    "Gerakan kurang konsisten. Perhatikan tempo naik-turun.":
        "Movement is inconsistent. Watch your up-down tempo.",
    "Gerakan leg raise kurang konsisten. Jaga tempo naik-turun kaki.":
        "Leg raise movement is inconsistent. Keep a steady leg up-down tempo.",
    "Gerakan lunge kurang konsisten. Jaga tempo & jarak langkah.":
        "Lunge movement is inconsistent. Keep a steady tempo and step length.",
    "Gerakan memakai momentum leher. Pegang posisi & gunakan otot perut.":
        "You are using neck momentum. Hold the position and engage your abdominal muscles.",
    "Gerakan pike push-up kurang konsisten. Jaga tempo turun-naik.":
        "Pike push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan plank up-down kurang konsisten. Jaga tempo turun-naik antara siku dan telapak.":
        "Plank up-down movement is inconsistent. Keep a steady tempo between elbows and palms.",
    "Gerakan push-up close grip kurang konsisten. Jaga tempo turun-naik.":
        "Close-grip push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan push-up diamond kurang konsisten. Jaga tempo turun-naik.":
        "Diamond push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan push-up kurang konsisten. Jaga tempo turun-naik.":
        "Push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan push-up lebar kurang konsisten. Jaga tempo turun-naik.":
        "Wide push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan reverse lunge kurang konsisten. Jaga tempo & jarak langkah.":
        "Reverse lunge movement is inconsistent. Keep a steady tempo and step length.",
    "Gerakan seated calf raise kurang konsisten. Jaga tempo naik-turun tumit.":
        "Seated calf raise movement is inconsistent. Keep a steady heel up-down tempo.",
    "Gerakan shoulder taps kurang konsisten. Jaga tempo tap kiri-kanan.":
        "Shoulder tap movement is inconsistent. Keep a steady left-right tap tempo.",
    "Gerakan single-leg calf raise kurang konsisten. Jaga tempo naik-turun tumit.":
        "Single-leg calf raise movement is inconsistent. Keep a steady heel up-down tempo.",
    "Gerakan single-leg glute bridge kurang konsisten. Jaga tempo naik-turun pinggul.":
        "Single-leg glute bridge movement is inconsistent. Keep a steady hip up-down tempo.",
    "Gerakan squat plie kurang konsisten. Jaga tempo turun-naik.":
        "Squat plie movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan squat sumo kurang konsisten. Jaga tempo turun-naik.":
        "Sumo squat movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan superman kurang konsisten. Jaga tempo angkat-turun tetap terkontrol.":
        "Superman movement is inconsistent. Keep the lift-lower tempo controlled.",
    "Gerakan swimming kurang konsisten. Jaga irama kaki-tangan bergantian.":
        "Swimming movement is inconsistent. Keep a steady alternating leg-arm rhythm.",
    "Gerakan tap bahu terlalu kecil.":
        "Shoulder tap movement is too small.",
    "Gerakan triceps push-up kurang konsisten. Jaga tempo turun-naik.":
        "Triceps push-up movement is inconsistent. Keep a steady down-up tempo.",
    "Gerakan wall walk kurang konsisten. Jaga tempo langkah tangan tetap terkontrol.":
        "Wall walk movement is inconsistent. Keep the hand-step tempo controlled.",
    "Jangkauan wall walk kurang. Dekatkan kaki ke dinding lebih jauh.":
        "Wall walk reach is insufficient. Bring your feet closer to the wall.",
    "Jangkauan wall walk sudah sangat baik.":
        "Wall walk reach is excellent.",
    "Kedalaman decline push-up kurang. Turunkan dada lebih dalam.":
        "Decline push-up depth is insufficient. Lower your chest further.",
    "Kedalaman decline push-up sudah sangat baik.":
        "Decline push-up depth is excellent.",
    "Kedalaman incline push-up kurang. Turunkan dada lebih dalam.":
        "Incline push-up depth is insufficient. Lower your chest further.",
    "Kedalaman incline push-up sudah sangat baik.":
        "Incline push-up depth is excellent.",
    "Kedalaman jump squat kurang. Turunkan pinggul lebih dalam sebelum melompat.":
        "Jump squat depth is insufficient. Lower your hips further before jumping.",
    "Kedalaman jump squat sudah sangat baik.":
        "Jump squat depth is excellent.",
    "Kedalaman lunge kurang. Turunkan lutut belakang lebih dalam.":
        "Lunge depth is insufficient. Lower your back knee further.",
    "Kedalaman lunge sudah sangat baik.":
        "Lunge depth is excellent.",
    "Kedalaman pike push-up kurang. Turunkan kepala ke arah lantai.":
        "Pike push-up depth is insufficient. Lower your head toward the floor.",
    "Kedalaman pike push-up sudah sangat baik.":
        "Pike push-up depth is excellent.",
    "Kedalaman push-up close grip kurang. Turunkan dada lebih dalam.":
        "Close-grip push-up depth is insufficient. Lower your chest further.",
    "Kedalaman push-up close grip sudah sangat baik.":
        "Close-grip push-up depth is excellent.",
    "Kedalaman push-up diamond kurang. Turunkan dada ke arah kedua tangan.":
        "Diamond push-up depth is insufficient. Lower your chest toward both hands.",
    "Kedalaman push-up diamond sudah sangat baik.":
        "Diamond push-up depth is excellent.",
    "Kedalaman push-up kurang. Turunkan dada lebih dekat ke lantai.":
        "Push-up depth is insufficient. Lower your chest closer to the floor.",
    "Kedalaman push-up lebar kurang. Turunkan dada di antara kedua telapak tangan.":
        "Wide push-up depth is insufficient. Lower your chest between your palms.",
    "Kedalaman push-up lebar sudah sangat baik.":
        "Wide push-up depth is excellent.",
    "Kedalaman push-up sudah sangat baik.":
        "Push-up depth is excellent.",
    "Kedalaman reverse lunge kurang. Turunkan lutut belakang lebih dalam.":
        "Reverse lunge depth is insufficient. Lower your back knee further.",
    "Kedalaman reverse lunge sudah sangat baik.":
        "Reverse lunge depth is excellent.",
    "Kedalaman squat kurang. Usahakan turun lebih dalam.":
        "Squat depth is insufficient. Try to go lower.",
    "Kedalaman squat plie kurang. Buka pinggul & turun lebih dalam.":
        "Squat plie depth is insufficient. Open your hips and go lower.",
    "Kedalaman squat plie sudah sangat baik.":
        "Squat plie depth is excellent.",
    "Kedalaman squat sudah sangat baik.":
        "Squat depth is excellent.",
    "Kedalaman squat sumo kurang. Buka kaki & turun lebih dalam.":
        "Sumo squat depth is insufficient. Widen your stance and go lower.",
    "Kedalaman squat sumo sudah sangat baik.":
        "Sumo squat depth is excellent.",
    "Kedalaman triceps push-up kurang. Turunkan dada lebih dalam.":
        "Triceps push-up depth is insufficient. Lower your chest further.",
    "Kedalaman triceps push-up sudah sangat baik.":
        "Triceps push-up depth is excellent.",
    "Ketinggian calf raise kurang. Naikkan tumit setinggi mungkin.":
        "Calf raise height is insufficient. Rise onto your toes as high as possible.",
    "Ketinggian calf raise sudah sangat baik.":
        "Calf raise height is excellent.",
    "Ketinggian calf raise step kurang. Turunkan tumit di bawah bibir step & naikkan jinjit setinggi mungkin.":
        "Calf raise step height is insufficient. Lower your heel below the step edge and rise onto your toes as high as possible.",
    "Ketinggian calf raise step sudah sangat baik.":
        "Calf raise step height is excellent.",
    "Ketinggian donkey kick kurang. Angkat kaki lebih tinggi ke arah langit-langit.":
        "Donkey kick height is insufficient. Raise your leg higher toward the ceiling.",
    "Ketinggian donkey kick sudah sangat baik.":
        "Donkey kick height is excellent.",
    "Ketinggian glute bridge kurang. Angkat pinggul lebih tinggi.":
        "Glute bridge height is insufficient. Lift your hips higher.",
    "Ketinggian glute bridge sudah sangat baik.":
        "Glute bridge height is excellent.",
    "Ketinggian leg raise kurang. Angkat kaki lebih tinggi ke atas.":
        "Leg raise height is insufficient. Lift your legs higher.",
    "Ketinggian leg raise sudah sangat baik.":
        "Leg raise height is excellent.",
    "Ketinggian seated calf raise kurang. Naikkan tumit setinggi mungkin.":
        "Seated calf raise height is insufficient. Rise onto your toes as high as possible.",
    "Ketinggian seated calf raise sudah sangat baik.":
        "Seated calf raise height is excellent.",
    "Ketinggian single-leg calf raise kurang. Naikkan tumit lebih tinggi.":
        "Single-leg calf raise height is insufficient. Rise onto your toes higher.",
    "Ketinggian single-leg calf raise sudah sangat baik.":
        "Single-leg calf raise height is excellent.",
    "Ketinggian single-leg glute bridge kurang. Angkat pinggul lebih tinggi.":
        "Single-leg glute bridge height is insufficient. Lift your hips higher.",
    "Ketinggian single-leg glute bridge sudah sangat baik.":
        "Single-leg glute bridge height is excellent.",
    "Kontrol gerakan back extension rendah. Jaga fase angkat dan turun tetap mulus dan terkendali.":
        "Back extension movement control is low. Keep the lift and lower phases smooth and controlled.",
    "Leher menegang memakai momentum. Fokus putaran torso, bukan kecepatan.":
        "Your neck tenses with momentum. Focus on torso rotation, not speed.",
    "Lingkaran lengan sudah sangat baik.":
        "Arm circle is excellent.",
    "Lingkaran lengan terlalu kecil. Perbesar radius gerakan.":
        "Arm circle is too small. Increase the movement radius.",
    "Pinggul terlalu banyak bergoyang. Jaga posisi pinggul tetap stabil.":
        "Your hips sway too much. Keep your hips stable.",
    "Pinggul terlalu banyak bergoyang. Jaga torso tetap sejajar lantai.":
        "Your hips sway too much. Keep your torso parallel to the floor.",
    "Pinggul terlalu banyak bergoyang. Jaga torso tetap sejajar sepanjang gerakan.":
        "Your hips sway too much. Keep your torso parallel throughout the movement.",
    "Pinggul terlalu banyak bergoyang. Jaga torso tetap stabil saat naik.":
        "Your hips sway too much. Keep your torso stable while lifting.",
    "Pinggul terlalu banyak bergoyang. Kencangkan core agar torso tetap sejajar.":
        "Your hips sway too much. Brace your core so your torso stays parallel.",
    "Pinggul terlalu banyak bergoyang. Kencangkan core agar torso tetap stabil.":
        "Your hips sway too much. Brace your core so your torso stays stable.",
    "Pinggul terlalu banyak bergoyang. Kencangkan core dan jaga siku dekat badan.":
        "Your hips sway too much. Brace your core and keep your elbows close to your body.",
    "Pinggul terlalu banyak bergoyang. Kencangkan core dan jaga torso lurus.":
        "Your hips sway too much. Brace your core and keep your torso straight.",
    "Pinggul terlalu banyak bergoyang. Kencangkan core saat push-up.":
        "Your hips sway too much. Brace your core during the push-up.",
    "Pinggul terlalu banyak bergoyang. Tekan punggung bawah ke matras.":
        "Your hips sway too much. Press your lower back into the mat.",
    "Pinggul terlalu banyak terangkat. Jaga pinggul tetap menempel lantai.":
        "Your hips lift too much. Keep your hips on the floor.",
    "Pinggul turun terlalu jauh. Jaga bentuk pike tetap tinggi.":
        "Your hips drop too far. Keep the pike position high.",
    "Posisi tahan V-Sit sudah dalam, pertahankan!":
        "Your V-Sit hold position is deep, keep it up!",
    "Posisi tahan V-Sit sudah sangat baik.":
        "V-Sit hold position is excellent.",
    "Posisi tahan calf raise sudah sangat baik.":
        "Calf raise hold position is excellent.",
    "Posisi tahan calf raise sudah tinggi, pertahankan!":
        "Your calf raise hold position is high, keep it up!",
    "Posisi tahan sudah stabil. Pertahankan!":
        "Your hold position is stable. Keep it up!",
    "Posisi tahan wall sit sudah dalam, pertahankan!":
        "Your wall sit hold position is deep, keep it up!",
    "Posisi tahan wall sit sudah sangat baik.":
        "Wall sit hold position is excellent.",
    "Posisi terlalu banyak bergoyang. Jaga lengan dan punggung tetap lurus.":
        "Position sways too much. Keep your arms and back straight.",
    "ROM back extension sudah sangat baik.":
        "Back extension ROM is excellent.",
    "ROM crunch bicycle kurang. Putar torso hingga siku mendekati lutut lawan.":
        "Bicycle crunch ROM is insufficient. Rotate your torso until your elbow approaches the opposite knee.",
    "ROM crunch bicycle sudah sangat baik.":
        "Bicycle crunch ROM is excellent.",
    "ROM crunch kurang. Angkat tubuh bagian atas lebih tinggi.":
        "Crunch ROM is insufficient. Lift your upper body higher.",
    "ROM crunch sudah sangat baik.":
        "Crunch ROM is excellent.",
    "ROM crunch swimming kurang. Jaga gerakan kaki & tangan tetap luas.":
        "Swimming crunch ROM is insufficient. Keep your arm and leg movements wide.",
    "ROM crunch swimming sudah sangat baik.":
        "Swimming crunch ROM is excellent.",
    "Torso terlalu banyak bergoyang. Jaga dada tetap menempel lantai.":
        "Torso sways too much. Keep your chest against the floor.",
    "Torso terlalu banyak bergoyang. Jaga posisi tubuh tetap stabil.":
        "Torso sways too much. Keep your body position stable.",
    "Torso terlalu banyak bergoyang. Jaga punggung tetap datar.":
        "Torso sways too much. Keep your back flat.",
    "Torso terlalu banyak bergoyang. Jaga siku tetap menempel badan.":
        "Torso sways too much. Keep your elbows against your body.",
    "Torso terlalu banyak bergoyang. Kencangkan core saat berjalan di dinding.":
        "Torso sways too much. Brace your core while walking on the wall.",
    "Torso terlalu banyak bergoyang. Kencangkan core saat memutar lengan.":
        "Torso sways too much. Brace your core while rotating your arms.",
    "Transisi kurang konsisten. Jaga tempo naik-pinggul dan kembali ke plank.":
        "Transition is inconsistent. Keep a steady hip-lift and return-to-plank tempo.",
    "Transisi plank up-down kurang dalam. Turunkan siku lebih dekat lantai.":
        "Plank up-down transition is too shallow. Lower your elbows closer to the floor.",
    "Transisi plank up-down sudah sangat baik.":
        "Plank up-down transition is excellent.",
    "Transisi plank → downward dog kurang dalam.":
        "Plank → downward dog transition is too shallow.",
    "Transisi plank → downward dog sudah sangat baik.":
        "Plank → downward dog transition is excellent.",
    "Tubuh bergoyang. Fokus pada satu titik & tegakkan torso.":
        "Your body sways. Focus on one point and keep your torso upright.",
    "Tubuh bergoyang. Jaga punggung tetap menempel dinding.":
        "Your body sways. Keep your back against the wall.",
    "Tubuh bergoyang. Jaga torso tegak & tumit tetap tinggi.":
        "Your body sways. Keep your torso upright and heels high.",
    "Tubuh bergoyang. Kencangkan otot perut dan punggung.":
        "Your body sways. Brace your abdominal and back muscles.",
    "Tubuh bergoyang. Pegang penyangga & jaga keseimbangan.":
        "Your body sways. Hold a support and keep your balance.",
    "Tubuh bergoyang. Pegang penyangga & jaga torso tegak.":
        "Your body sways. Hold a support and keep your torso upright.",
    "Tubuh terlalu banyak bergoyang. Fokuskan berat badan di tengah kaki.":
        "Your body sways too much. Center your weight over your feet.",
    "Tubuh terlalu banyak bergoyang. Jaga berat badan seimbang di kedua kaki.":
        "Your body sways too much. Keep your weight balanced on both legs.",
}


def feedback_en(message: str) -> str:
    """Terjemahan Inggris untuk satu pesan feedback (fallback: teks asli)."""
    return FEEDBACK_EN.get(message, message)


def feedbacks_en(messages: list[str]) -> list[str]:
    return [feedback_en(m) for m in messages]
