(function(){
    const actions=document.getElementById("dashboard-actions");
    const normalButton=document.getElementById("export-pdf");

    if(!actions||!normalButton||document.getElementById("export-ai-pdf"))return;

    const button=document.createElement("button");
    button.id="export-ai-pdf";
    button.className="button secondary";
    button.type="button";
    button.textContent="PDF con IA";
    button.title="Generar informe con interpretaciones y resumen de IA";

    normalButton.insertAdjacentElement("afterend",button);

    const showToast=(message,isError=false)=>{
        const box=document.getElementById("toast");
        if(!box)return;

        box.textContent=message;
        box.style.background=isError?"#c43c48":"#111a2a";
        box.classList.remove("hidden");

        clearTimeout(showToast.timer);
        showToast.timer=setTimeout(
            ()=>box.classList.add("hidden"),
            4500
        );
    };

    const setStatus=message=>{
        const element=document.getElementById("status");
        if(element)element.textContent=message;
    };

    function activeDashboardId(){
        const active=document.querySelector(
            "#dashboard-list [data-dashboard-id].active"
        );

        return active?Number(active.dataset.dashboardId):null;
    }

    function safeFileName(value){
        return String(value||"dashboard")
            .replace(/[^a-z0-9_-]+/gi,"-")
            .replace(/^-+|-+$/g,"")||"dashboard";
    }

    async function waitForPaint(){
        await new Promise(
            resolve=>requestAnimationFrame(()=>resolve())
        );

        await new Promise(
            resolve=>requestAnimationFrame(()=>resolve())
        );
    }

    // Cargar html2canvas únicamente cuando se necesite.
    async function loadHtml2Canvas(){
        if(window.html2canvas)return true;

        return new Promise(resolve=>{
            const script=document.createElement("script");

            script.src="https://cdn.jsdelivr.net/npm/html2canvas@1.4.1/dist/html2canvas.min.js";

            script.onload=()=>resolve(!!window.html2canvas);
            script.onerror=()=>resolve(false);

            document.head.appendChild(script);
        });
    }

    // Capturar las tarjetas KPI del dashboard.
    async function captureKpis(){
        const element=document.getElementById("kpi-grid");

        if(!element||!element.querySelector(".kpi-card")){
            return null;
        }

        const loaded=await loadHtml2Canvas();

        if(!loaded)return null;

        const actionButtons=[
            ...element.querySelectorAll(".kpi-actions")
        ];

        const previous=actionButtons.map(
            item=>item.style.visibility
        );

        actionButtons.forEach(
            item=>item.style.visibility="hidden"
        );

        try{
            const canvas=await window.html2canvas(element,{
                backgroundColor:"#ffffff",
                scale:2,
                useCORS:true,
                logging:false
            });

            return canvas.toDataURL("image/png");

        }catch(error){
            console.warn("No se pudo capturar el bloque KPI:",error);
            return null;

        }finally{
            actionButtons.forEach((item,index)=>{
                item.style.visibility=previous[index]||"";
            });
        }
    }

    // Capturar todos los gráficos.
    async function captureCharts(){
        const images={};

        const canvases=[
            ...document.querySelectorAll(
                "#chart-grid canvas[id^='visual-chart-']"
            )
        ];

        // Detener animaciones y dibujar el estado final.
        for(const canvas of canvases){
            const chart=window.Chart?.getChart?.(canvas);

            if(chart){
                chart.stop();
                chart.update("none");
            }
        }

        await waitForPaint();

        for(const canvas of canvases){
            const chart=window.Chart?.getChart?.(canvas);
            const chartCanvas=chart?.canvas||canvas;

            const id=chartCanvas.id.replace(
                /^visual-chart-/,
                ""
            );

            try{
                images[id]=chartCanvas.toDataURL("image/png");
            }catch(error){
                console.warn(
                    "No se pudo capturar el gráfico:",
                    id,
                    error
                );
            }
        }

        return images;
    }

    async function exportAiPdf(){
        const dashboardId=activeDashboardId();

        if(!dashboardId){
            showToast(
                "Selecciona un dashboard antes de generar el informe.",
                true
            );
            return;
        }

        const approved=confirm(
            "Para generar el informe con IA, DataLends enviará a OpenAI los KPI y los resultados agregados de los gráficos y tablas de este dashboard. No se enviarán las filas originales del archivo. ¿Deseas continuar?"
        );

        if(!approved)return;

        button.disabled=true;
        button.textContent="Analizando...";

        normalButton.disabled=true;

        setStatus("Analizando dashboard con IA...");

        try{
            const [chartImages,kpiImage]=await Promise.all([
                captureCharts(),
                captureKpis()
            ]);

            const response=await fetch(
                `/api/dashboards/${dashboardId}/ai-pdf`,
                {
                    method:"POST",
                    headers:{
                        "Content-Type":"application/json"
                    },
                    body:JSON.stringify({
                        chart_images:chartImages,
                        kpi_image:kpiImage
                    })
                }
            );

            const contentType=response.headers.get(
                "content-type"
            )||"";

            if(!response.ok){
                let message="No se pudo generar el informe con IA.";

                if(contentType.includes("application/json")){
                    const data=await response.json().catch(()=>({}));
                    message=data.error||message;
                }else{
                    const responseText=await response.text().catch(()=>"");
                    if(responseText)message=responseText.slice(0,350);
                }

                throw new Error(message);
            }

            const blob=await response.blob();

            if(!blob.size){
                throw new Error("El PDF generado está vacío.");
            }

            const fileUrl=URL.createObjectURL(blob);
            const link=document.createElement("a");

            const dashboardName=document.getElementById(
                "dashboard-name"
            )?.textContent;

            link.href=fileUrl;
            link.download=
                `DataLends-${safeFileName(dashboardName)}-con-IA.pdf`;

            document.body.appendChild(link);
            link.click();
            link.remove();

            setTimeout(
                ()=>URL.revokeObjectURL(fileUrl),
                1500
            );

            setStatus("Informe con IA generado");
            showToast("Informe PDF con IA descargado.");

        }catch(error){
            setStatus("Error al generar informe con IA");

            showToast(
                error.message||"No se pudo generar el informe con IA.",
                true
            );

        }finally{
            button.disabled=false;
            button.textContent="PDF con IA";
            normalButton.disabled=false;
        }
    }

    button.addEventListener("click",exportAiPdf);
})();