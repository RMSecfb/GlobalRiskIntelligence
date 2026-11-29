const workflow = "https://api.github.com/repos/RMSecfb/GlobalRiskIntelligence/actions/workflows/update.yml/dispatches";
export default {
  async scheduled(controller, env) {
    if (!env.GITHUB_ACTIONS_TOKEN) throw new Error("Missing GITHUB_ACTIONS_TOKEN");
    const stamp = new Date(controller.scheduledTime).toISOString();
    for (let attempt = 0; attempt < 3; attempt++) {
      let response;
      try {
        response = await fetch(workflow, {
          method:"POST",
          headers:{
            Authorization:"Bearer "+env.GITHUB_ACTIONS_TOKEN,
            Accept:"application/vnd.github+json",
            "Content-Type":"application/json",
            "User-Agent":"RMSecfb-GlobalRiskIntelligence",
          },
          body:JSON.stringify({ref:"main",inputs:{scheduled_at:stamp}}),
        });
      } catch (error) {
        if (attempt === 2) throw error;
      }
      if (response?.ok) return;
      if (response && response.status < 500 && response.status !== 429) {
        throw new Error("GitHub dispatch rejected, HTTP "+response.status);
      }
      if (attempt < 2) await new Promise(resolve=>setTimeout(resolve,1000*2**attempt));
    }
    throw new Error("GitHub dispatch failed after three attempts");
  },
};
