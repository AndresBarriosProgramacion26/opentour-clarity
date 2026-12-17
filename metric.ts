type Metrics = {exact:number, vocabulary:number, bigram:number};
class SourceMetric extends HTMLElement {
  show(name:string, metrics:Metrics) {
    const heading = document.createElement('strong');
    heading.textContent = name;
    const line = document.createElement('p');
    line.textContent = 'Exact '+metrics.exact.toFixed(1)+'% · Vocabulary '+metrics.vocabulary.toFixed(1)+'% · Pairs '+metrics.bigram.toFixed(1)+'%';
    this.replaceChildren(heading,line);
  }
}
customElements.define('source-metric',SourceMetric);
