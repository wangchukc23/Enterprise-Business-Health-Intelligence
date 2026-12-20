let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_manufacturing_errors.csv"), [Delimiter=",", Columns=16, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Partition", type text}, {"Policy", type text}, {"N", Int64.Type}, {"ActualMean", type number}, {"PredictedMean", type number}, {"UnderCount", Int64.Type}, {"OverCount", Int64.Type}, {"ExactCount", Int64.Type}, {"TotalUnderDays", type number}, {"TotalOverDays", type number}, {"MeanUnderDaysAll", type number}, {"MeanOverDaysAll", type number}, {"MeanUnderDaysConditional", type number}, {"MeanOverDaysConditional", type number}, {"MAE", type number}, {"Bias", type number}}, "en-US")
in
    Typed
