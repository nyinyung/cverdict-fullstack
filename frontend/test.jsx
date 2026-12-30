
<section
  className={`bottom-curtain ${curtainOpen ? "open" : ""}`}
  aria-label="Panel kontrol CVerdict"
>
  {/* CURTAIN HANDLE */}
  <button
    type="button"
    className="curtain-handle"
    onClick={() => setCurtainOpen((prev) => !prev)}
    aria-label={curtainOpen ? "Tutup panel" : "Buka panel"}
  >
    <span className="curtain-arrow">
      {curtainOpen ? "↓" : "↑"}
    </span>
  </button>

  {/* MAIN CONTENT */}
  <div className="curtain-content">

    {/* PART 1: UPLOAD MANAGEMENT */}
    <div className="mt-4 space-y-4">
      {/* Seluruh kode Upload CV */}
      {/* Hanya satu Selected Files */}
      {/* Hanya satu Upload Button */}
      {/* Uploaded Files */}
    </div>

    {/* PART 2: KEYWORD MANAGEMENT */}
    <div className="mt-5 space-y-4">
      {/* Section Header */}
      {/* Add Keyword Form */}
      {/* Keyword Rules */}
      {/* Edit dan Delete */}
    </div>

    {/* PART 3: SCREENING CONFIGURATION */}
    <div className="mt-5 space-y-4">
      {/* Configuration Header */}
      {/* Configuration Information */}
      {/* Configuration Inputs */}

      {/* Configuration Preview - SATU KALI */}
      {/* Configuration Actions - SATU KALI */}
    </div>

  </div>
</section>
